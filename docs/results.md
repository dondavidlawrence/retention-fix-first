# Results

Simulated data only (featured terminals: seed 6; comparison batches: seeds 101 and 202). Groups with fewer than 10 drivers are left out of every figure.

## North terminal

83 drivers (average seats) in the groups shown, 45 left this year (54% turnover). 6 drivers in a group too small to show are left out.

**Fix first:** Audit pay corrections, starting with the Dedicated group.

| group         |   drivers |   left this year |   turnover % |   promised home times |   On the promised day % |   1 to 2 days late % |   3 or more days late % |   Missed % |   avg days late when late |   pay corrections per 100 paychecks |   week-to-week miles swing % |   avg hours waiting for a load |
|:--------------|----------:|-----------------:|-------------:|----------------------:|------------------------:|---------------------:|------------------------:|-----------:|--------------------------:|------------------------------------:|-----------------------------:|-------------------------------:|
| Dedicated     |        33 |               25 |           75 |                  1686 |                      83 |                   10 |                       4 |          3 |                       2.1 |                                16.5 |                            8 |                            6.9 |
| Regional      |        28 |               10 |           36 |                  1425 |                      83 |                   10 |                       3 |          3 |                       2.1 |                                 7.5 |                            8 |                            7   |
| Over the road |        22 |               10 |           46 |                   371 |                      82 |                    9 |                       4 |          5 |                       2.3 |                                 2.5 |                           11 |                            7.1 |

What lines up with drivers leaving (per 100 driver-months):

| problem                        |   driver-weeks with it |   share of driver-weeks |   left per 100 driver-months, with it |   left per 100 driver-months, same groups without it |   departures beyond the without rate | group with the most of it   |
|:-------------------------------|-----------------------:|------------------------:|--------------------------------------:|-----------------------------------------------------:|-------------------------------------:|:----------------------------|
| Paychecks needing corrections  |                   2101 |                      49 |                                   5.7 |                                                  2.5 |                                 16.6 | Dedicated                   |
| Home time not kept as promised |                    811 |                      19 |                                   7.9 |                                                  3.3 |                                  9.3 | Over the road               |
| Miles swinging week to week    |                     73 |                       2 |                                  11   |                                                  3.4 |                                  1.4 | Over the road               |
| Long waits for a load          |                     17 |                       0 |                                   0   |                                                  4.6 |                                  0   | Dedicated                   |

## South terminal

87 drivers (average seats) in the groups shown, 46 left this year (53% turnover). 7 drivers in a group too small to show are left out.

**Fix first:** Review dispatch planning and home-time commitments, starting with the Over the road group.

| group         |   drivers |   left this year |   turnover % |   promised home times |   On the promised day % |   1 to 2 days late % |   3 or more days late % |   Missed % |   avg days late when late |   pay corrections per 100 paychecks |   week-to-week miles swing % |   avg hours waiting for a load |
|:--------------|----------:|-----------------:|-------------:|----------------------:|------------------------:|---------------------:|------------------------:|-----------:|--------------------------:|------------------------------------:|-----------------------------:|-------------------------------:|
| Over the road |        31 |               26 |           83 |                   529 |                      52 |                   24 |                      12 |         12 |                       2.3 |                                 2.1 |                            8 |                           12   |
| Regional      |        30 |               13 |           44 |                  1523 |                      72 |                   13 |                       9 |          6 |                       2.5 |                                 1.5 |                            8 |                            7   |
| Dedicated     |        26 |                7 |           27 |                  1334 |                      82 |                   11 |                       4 |          3 |                       2.3 |                                 1.9 |                            8 |                            7.1 |

What lines up with drivers leaving (per 100 driver-months):

| problem                        |   driver-weeks with it |   share of driver-weeks |   left per 100 driver-months, with it |   left per 100 driver-months, same groups without it |   departures beyond the without rate | group with the most of it   |
|:-------------------------------|-----------------------:|------------------------:|--------------------------------------:|-----------------------------------------------------:|-------------------------------------:|:----------------------------|
| Home time not kept as promised |                   1648 |                      36 |                                   5.8 |                                                  3.5 |                                  9.4 | Over the road               |
| Paychecks needing corrections  |                    574 |                      13 |                                   8.4 |                                                  3.4 |                                  7.2 | Dedicated                   |
| Long waits for a load          |                    592 |                      13 |                                   6.8 |                                                  5.9 |                                  1.2 | Over the road               |
| Miles swinging week to week    |                     10 |                       0 |                                   0   |                                                  3.7 |                                  0   | Regional                    |

## Rule vs model on a later batch

Each row is a route group at the start of a four-week period, described by its last 8 weeks. "High turnover ahead" means the group lost at least 13.6 drivers per 100 seats over the next 8 weeks, the top quarter of the training batch. The model trained on 60 simulated terminals and was graded on 60 different ones (1686 group-periods, 410 with high turnover ahead).

| method                                                                                  |   flags |   high-turnover groups caught |   missed |   false flags | share caught   | share of flags that were right   |
|:----------------------------------------------------------------------------------------|--------:|------------------------------:|---------:|--------------:|:---------------|:---------------------------------|
| Rule (home time on the promised day under 70%, or 8+ pay corrections per 100 paychecks) |     478 |                           192 |      218 |           286 | 47%            | 40%                              |
| Model (same number of flags)                                                            |     478 |                           217 |      193 |           261 | 53%            | 45%                              |

High-turnover group-periods each method missed, by the problem the simulation set:

| problem the simulation set              |   high-turnover group-periods |   rule missed |   model missed |
|:----------------------------------------|------------------------------:|--------------:|---------------:|
| Miles swinging week to week             |                           108 |            76 |             22 |
| Home time not kept as promised          |                            92 |            24 |             41 |
| No problem set (chance and new drivers) |                            79 |            73 |             74 |
| Paychecks needing corrections           |                            75 |            16 |             31 |
| Long waits for a load                   |                            56 |            29 |             25 |

False flags (flagged, but turnover stayed under the mark), by the problem the simulation set:

| problem the simulation set              |   rule false flags |   model false flags |
|:----------------------------------------|-------------------:|--------------------:|
| Home time not kept as promised          |                122 |                  66 |
| Paychecks needing corrections           |                106 |                  67 |
| No problem set (chance and new drivers) |                 25 |                  36 |
| Long waits for a load                   |                 23 |                  57 |
| Miles swinging week to week             |                 10 |                  35 |

Many of the rule's false flags are groups with a real home-time or pay problem whose drivers hadn't started leaving yet. That's a flag worth having even though it counts as false here.
