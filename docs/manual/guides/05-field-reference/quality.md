# Fields: Quality

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `quality.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `quality_name` | Full recipe in the market format | Calc (editable) | 30×30 / 76×68 / 63" | — | — | — |
| `tana_count` | Thickness of the warp yarn. Higher count = finer, thinner yarn | Input | 30 | — | — | required |
| `tana_yarn_type` | Material of the warp yarn | Dropdown | Cotton | — | — | required |
| `bana_count` | Thickness of the weft yarn | Input | 30 | — | — | required |
| `bana_yarn_type` | Material of the weft yarn | Dropdown | Cotton | — | — | required |
| `epi` | Number of tana threads side by side in one inch of cloth width | Input | 76 | — | — | required |
| `ppi` | How many bana (weft) threads are packed into one inch of cloth along its length. More picks = heavier, closer cloth, and the loom takes longer to weave a meter. | Input | 68 | — | picks for pay, meters from counter, bana per meter | required |
| `width_in` | Width of the finished grey cloth, in inches | Input | 63 | — | — | required |
| `weave` | Pattern in which tana and bana cross | Dropdown | Plain | — | — | required |
| `tana_crimp_pct` | Extra tana length used because threads go up and down in weaving; beam length is longer than cloth length | Default | 8% → 1,080 m beam = 1,000 m cloth | — | — | required |
| `bana_crimp_pct` | Extra bana length; cloth on the loom (reed width) is wider than finished cloth | Default | 5% | — | — | required |
| `wastage_pct` | Normal yarn loss in sizing and weaving | Default | 3% | — | — | required |
| `sale_rate` | Default price per meter (grey, printed) and per piece (packed) | Input | 200 / 280 / 950 | — | — | money |
| `reed_count` | Number of dents (gaps) per inch in the reed (the comb on the loom that spaces the tana) | Input | 38 | — | — | — |
| `ends_per_dent` | Tana threads passed through each dent | Input | 2 | — | — | — |
| `selvedge_ends` | Extra tana threads at both edges (kinara) to make strong edges | Input | 48 | — | — | — |
| `than_length` | Normal length of one roll | Input | 100 | — | — | — |
| `rate_printed` | Default price per meter of printed cloth | Input | 280 | — | — | money |
| `rate_packed` | Default price per piece of packed cloth | Input | 950 | — | — | money |
| `conversion_rate` | Default job-work fee per pick | Input | 0.30 | — | — | money |
| `quality_code` | Short code for this cloth recipe | Auto-no. | Q-01 | — | — | — |
| `total_ends` | All tana threads across the beam | Calc | 4,788 | EPI × Width + Selvedge | — | — |
| `reed_width` | Width of the tana in the reed, before the cloth narrows | Calc | 66.15 | Width × (1 + Bana Crimp) | — | — |
| `tana_lbs_m` | Weight of tana yarn in one meter of cloth | Calc | 0.2244 | Ends × 1.0936 × (1 + Tana Crimp) ÷ (840 × Tana Count) | — | — |
| `bana_lbs_m` | Weight of bana yarn in one meter of cloth | Calc | 0.1952 | PPI × 39.37 × Reed Width ÷ 36 ÷ (840 × Bana Count) | — | — |
| `yarn_lbs_m` | Total yarn to buy for one meter | Calc | 0.4322 | (Tana + Bana Pounds/m) × (1 + Wastage) | — | — |
| `picks_per_m` | Picks in one meter; used for pick-based pay and conversion bills | Calc | 2,677 | PPI × 39.37 | — | — |
| `gsm` | Weight of one square meter of cloth in grams | Calc | 119 | (Tana + Bana Pounds/m) × 453.59 ÷ (Width × 0.0254) | — | — |
| `expected_m_day` | Meters one loom can weave in a day, per loom type | Calc | 140 rpm → 60.2 | RPM × 60 × 24 × target efficiency ÷ picks per meter | — | — |
| `contract_rate` | Weaver rate per meter for each grade | Linked (Rate Card) | A 20 · B 15 | — | — | needs `view_salaries`; money |
| `latest_cost` | Latest cost of one meter, from the Cost Sheet | Calc | 263.33 | From the Cost Sheet | — | needs `view_costs_profit`; money |
| `active` | Untick to stop using it in new entries | — | — | — | — | — |
