# How Automated Driving Changes Rush Hour in Ingolstadt

SUMO simulations of adaptive cruise control (ACC) and cooperative adaptive cruise control (CACC) in mixed traffic. Seminar project by Amaan Attar, Smart Mobility, Technische Hochschule Ingolstadt.

![Rush-hour results](figures/charts/main_rush_hour.png)

**Result in short:** with a time gap slightly longer than that of the human driver, ACC makes rush hour worse. CACC stays close to human-driven traffic.

## Key results, rush hour (16–17 h)

| Share of ACC/CACC cars | Goethe-Schiller delay, ACC | Goethe-Schiller delay, CACC | A9 to THI, ACC | A9 to THI, CACC |
|---|---|---|---|---|
| 0 % | 93 s | 93 s | 6.8 min | 6.8 min |
| 10 % | 98 s (+5 %) | 94 s (+1 %) | 6.8 min | 6.9 min |
| 25 % | 107 s (+14 %) | 96 s (+3 %) | 7.0 min | 6.9 min |
| 50 % | 142 s (+52 %) | 98 s (+5 %) | 9.1 min | 6.8 min |
| 75 % | 311 s (+233 %) | 99 s (+6 %) | 12.7 min | 6.9 min |
| 100 % | 577 s (+517 %) | 92 s (-1 %) | 18.1 min | 6.9 min |

Mean of five runs. Delay changes are relative to the baseline (0 %), in which all vehicles are human-driven.

## Charts of the paper

| Figure | File in `figures/charts/` | Shows |
|---|---|---|
| Fig. 2 | `gs_delay` | Delay at Goethe-Schiller |
| Fig. 3 | `a9_travel_time` | Travel time between the A9 and THI |
| Fig. 4 | `gs_stops` | Stops at Goethe-Schiller |
| Fig. 6 | `compare_areas` | Change in delay, both areas compared |
| Fig. 7 | `a9_energy` | Electricity use and CO₂ emissions on the commute |

![Change in delay in both study areas](figures/charts/compare_areas.png)

## Study design

- **Goethe-Schiller intersection:** about 800 × 800 m, at 9–10 h, 12–13 h and 16–17 h.
- **A9–THI commute:** about 2.2 km between the motorway exit Ingolstadt-Nord and THI, at 7–8 h, 12–13 h and 16–17 h, with 30 test cars per hour and direction (half electric, half petrol).
- **Runs:** 0, 10, 25, 50, 75 and 100 % ACC or CACC cars, five random seeds each. 165 runs per area, 330 in total. SUMO 1.29.0, time step 0.1 s.

| | Human | ACC | CACC |
|---|---|---|---|
| SUMO model | Krauss, sigma 0.5 | ACC | CACC |
| Time gap `tau` | 1.25 s | 1.4 s | 0.6 s (1.0 s behind a car without CACC) |
| May cross after yellow | up to 1.8 s | up to 1.8 s | up to 1.8 s |

The ACC and CACC gaps are assumptions. The human gap was calibrated to a saturation flow of about 2000 vehicles per hour and lane.

## Folders

| Folder | Contents |
|---|---|
| `scripts/` | Cut the study areas out of the city model, run all simulations, demos |
| `simulation/` | Rush-hour scenarios that open directly in sumo-gui (seed 1) |
| `results/` | Raw results of all runs, summary tables, scripts for tables and charts |
| `figures/` | Charts and sumo-gui screenshots |

## Watch a scenario

```bash
pip install eclipse-sumo==1.29.0
cd simulation/goethe_schiller
sumo-gui -c rush_hour_acc100.sumocfg
```

Each area has five scenarios: `0pct_baseline`, `acc50`, `acc100`, `cacc50` and `cacc100`.

## Repeat the study

1. Download the city model from [TUM-VT/sumo_ingolstadt](https://github.com/TUM-VT/sumo_ingolstadt).
2. In `scripts/goethe_schiller` and in `scripts/a9_thi`, run:
   ```bash
   python 1_prepare.py PATH/TO/sumo_ingolstadt/simulation
   python 2_run.py all
   ```
3. `scripts/goethe_schiller/2_run.py` runs one controller at a time and is set to CACC. For ACC, change the line `AV = ...` to `carFollowModel="ACC" tau="1.4"`, keep the yellow-light setting, and run it again. Rename each `results.csv` to `results_cacc.csv` or `results_acc.csv`, because the next run overwrites it.
4. `scripts/a9_thi/2_run.py` runs both controllers.

To rebuild the tables and charts from the raw results in this repository:

```bash
cd results
pip install pandas matplotlib
python make_summary.py
python plot_paper_figures.py
```

`results/raw_goethe_schiller_cacc_first_series.csv` is the first CACC series, in which only human drivers could cross shortly after yellow. It is kept for the sensitivity check.

## Limitations

- One day of traffic (16 September 2020), without buses, cyclists or pedestrians.
- The cut-out areas were not compared with local traffic counts.
- Near gridlock (75–100 % ACC in rush hour), SUMO teleports many vehicles and many test cars do not finish. Real delays could be longer.
- The separate queue test behind the saturation flows (1991, 1755 and 2320 vehicles per hour) is not included as a script.

## Sources and licence of the city model

The road networks, traffic and signal plans in `simulation/` were cut from the [SUMO model of Ingolstadt](https://github.com/TUM-VT/sumo_ingolstadt) by AUDI AG and the Chair of Traffic Engineering and Control, Technical University of Munich. They are distributed under the Apache License 2.0 (`simulation/LICENSE-sumo_ingolstadt.md`). Changes: reduced to the two study areas, passenger-car types replaced by the types above, signal plans limited to the remaining traffic lights.

M. Harth, M. Langer and K. Bogenberger, "Automated calibration of traffic demand and traffic lights in SUMO using real-world observations," *SUMO Conference Proceedings*, vol. 2, pp. 133–148, 2022, doi: [10.52825/scp.v2i.120](https://doi.org/10.52825/scp.v2i.120).
