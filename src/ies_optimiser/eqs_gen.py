#!/usr/bin/env python
# -*- coding: utf-8 -*-
# Gréoux Research (2024). IES Optimiser: a linear optimiser-based integrated energy system modelling environment. https://github.com/greoux-research/ies-optimiser


from ies_optimiser import chk
from ies_optimiser import fcn as u
from ies_optimiser.formats import pointer


def define(glop, s, opts, stat, cfg):

    # --- --- --- --- --- --- --- --- --- Solver vars & cons: generators (gen)

    for n, gen in enumerate(s['generator']):

        # *_c_prod

        llim = gen['l_prod'][0]
        ulim = gen['l_prod'][1]

        if gen['c_prod'] < 0:

            # Capacity

            name = gen['iden'] + '_c_prod'
            gen['c_prod'] = glop.NumVar(llim, ulim, name)

            stat['capa'] += 1

        # *_e_prod_[i]

        for i in range(0, cfg.hours):

            # Electricity output

            # Hourly output is non-negative and limited by the capacity and
            # availability relations below. l_prod bounds the installed capacity,
            # not the operating point: reusing it here turned a minimum plant
            # size into a minimum output in every hour of the year.

            name = gen['iden'] + '_e_prod_' + str(i)
            gen['e_prod'].append(glop.NumVar(0, glop.infinity(), name))

            stat['outp'] += 1

        # set of constraints: generation is limited by capacity

        cf = u.cf_h(gen['profile'], gen['capacity_factor'], gen['iden'], hours=cfg.hours, base=cfg.profile_base)

        # if the generator is thermal
        # and if it is coupled to a thermal p2x

        if gen['type'] == 'elec + ther':

            gen['a'] = 0
            gen['b'] = 0

            # ---

            for p2x in s['p2x']:

                if p2x['type'] == 'elec + ther' and gen['iden'] in p2x['supply_sources']:

                    # Obtained, or refused with a ThermoError, by the same
                    # function the validate command uses (chk.cogeneration).

                    gen['a'], gen['b'] = chk.cogeneration(gen, p2x, cfg, path=pointer('generator', n))

                    break

            # ---

            if gen['a'] > 0 and gen['b'] > 0:
                a = gen['a']
                heat_per_throughput = gen.get('steam_share', 1.0) * gen['b']
                for i in range(cfg.hours):
                    name = gen['iden'] + '_h_prod_' + str(i)
                    heat = glop.NumVar(0, glop.infinity(), name)
                    gen['h_prod'].append(heat)
                    stat['outp'] += 1

                for i in range(cfg.hours):
                    heat = gen['h_prod'][i]
                    throughput = gen['e_prod'][i] + a * heat
                    # The steam-cycle share supplies the extractable throughput.
                    # Cost accounting still uses the total electrical equivalent.
                    glop.Add(throughput <= min(cf[i], 1.0) * gen['c_prod'])
                    glop.Add(heat <= heat_per_throughput * throughput)
                    stat['cons'] += 2
                continue

            gen['type'] = 'elec'

        for i in range(0, cfg.hours):

            glop.Add(gen['e_prod'][i] <= cf[i] * gen['c_prod'])

            stat['cons'] += 1

            # Nameplate, added only in the hours that need it. A normalised
            # profile may exceed one wherever the requested capacity_factor is
            # above the profile's own mean/max ratio, and there the availability
            # relation no longer holds output to the installed capacity. Where
            # cf <= 1 it is the tighter of the two and already implies this, so
            # adding the row everywhere would only enlarge the problem.

            if cf[i] > 1.0:

                glop.Add(gen['e_prod'][i] <= gen['c_prod'])

                stat['cons'] += 1
