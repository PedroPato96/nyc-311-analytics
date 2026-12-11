# NYC 311: what 3.7 million service requests say about how a city answers

An analysis of every request made to New York City's 311 line in 2025: what people ask for, when they ask, which agencies close requests fast or slow, and where the data itself can't be taken at face value.

Built with **SQL (SQLite)**, **Python (pandas, matplotlib)** and public data from [NYC Open Data](https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9).

**Interactive dashboard:** [NYC 311 service requests, 2025 on Tableau Public](https://public.tableau.com/app/profile/pedro.ricardo7500/viz/NYC311ServiceRequests2025/NYC311servicerequests2025). Filter by borough and channel to see monthly volume, the top problems and how fast each agency closes requests.

![Median time to close a request, by agency](docs/resolution_by_agency.png)

---

## The question

311 is New York's non-emergency line: noise, illegal parking, no heat, potholes, rats. In practice it is one of the largest service desks in the world, with dozens of agencies behind a single front door.

I wanted to answer the questions I would ask of any service desk:

1. What drives the volume, and when does it arrive?
2. How long does it take to close a request, and who is slow?
3. Is the same problem handled differently depending on where you live?
4. Which numbers in the data can be trusted, and which ones only look like they can?

## Data

| | |
|---|---|
| Source | NYC Open Data, *311 Service Requests from 2020 to Present* |
| Period | Jan 1 to Dec 31, 2025 |
| Rows | **3,655,759** requests, one per row, no duplicate keys |
| Columns kept | 15 of 40+: dates, agency, problem type and detail, status, channel, borough, ZIP, coordinates |

The raw extract is not in the repository (157 MB compressed). `scripts/download_311.py` rebuilds it from the public API.

## Data quality first

Before measuring speed, every row gets a `quality_flag`:

| Flag | Requests | Share | Meaning |
|---|---:|---:|---|
| `ok` | 3,519,876 | 96.3% | closed, with a plausible duration |
| `instant_close` | 73,837 | 2.0% | closed in under a minute (auto-closed or duplicates) |
| `open` | 54,232 | 1.5% | not closed yet |
| `over_1_year` | 6,898 | 0.2% | took more than a year (stale records) |
| `closed_before_created` | 916 | <0.1% | closing date earlier than the opening date |

All resolution times below use `ok` rows only, and medians rather than averages, because durations have a very long tail.

One pattern does not show up as an error, but it is not real either: **the Health Department closes many requests at almost exactly 60 days**. That covers 98% of *Mobile Food Vendor* requests, 86% of *Food Establishment* requests and 62% of *Smoking or Vaping* requests, while *Rodent* and *Indoor Air Quality* requests from the same agency never land on that mark. That looks like an administrative time-out, not a 60-day fix. Anyone ranking agencies by "time to resolve" without checking would get this wrong.

## Findings

**1. Two problems make up more than a quarter of all requests.** Illegal parking (15.8%) and residential noise (12.7%) add up to 28.5% of the year. The 15 most common problem types cover 65%.

![The 15 most common problems](docs/top_problems.png)

**2. The NYPD takes almost half the volume and is by far the fastest.** It receives 47% of all requests and closes half of them within 1.3 hours. At the other end, the Taxi and Limousine Commission takes a median of 69 days, and the Buildings Department 19 days, with 1 in 10 requests open for more than six months.

**3. The heating season drives the calendar.** Heat/Hot Water requests go from 67,229 in January (19% of all requests that month) to 2,929 in August (1%). January is the busiest month of the year. Of the 92,821 fewer requests in February, 26,530 (29%) are heat alone; the rest is mostly the shorter month.

**4. Saturday night is its own peak.** On weekdays requests cluster between 9 am and 4 pm. On Saturdays the busiest hours are 10 pm to midnight, and 63% of those requests are about noise.

![When New Yorkers call 311](docs/weekday_hour.png)

**5. Same problem, very different wait depending on the borough.** Graffiti is closed in a median of 15 hours on Staten Island and 18 days in Queens, a 29x gap. Construction and plumbing issues in housing take 12.7x longer in Queens than in Manhattan. These gaps are large enough to be worth a closer look before calling them a difference in service: they may also reflect how each borough's offices close tickets.

**6. "Mobile app requests close 5x faster" is a trap.** On average, app requests close in 2.5 days and phone requests in 11.8. But inside the same problem type the channels are nearly identical (illegal parking: 2.9 to 3.5 hours across channels), and for residential noise the app is actually the slowest. The app is simply used more for problems that close fast. A dashboard that showed the raw averages would suggest pushing everyone to the app for the wrong reason.

## What I would tell the 311 team

- **Fix the definition of "closed" before using it as a KPI.** Time-outs (the 60-day closures) and instant closes should be tracked separately from real resolutions.
- **Staff the heating season.** Heat requests grow more than 20-fold from summer to winter; capacity planning for HPD should follow that curve.
- **Look into the borough gaps** for graffiti and housing repairs, starting with how each office closes requests.
- **Compare channels within problem types**, never on raw averages.

## How the analysis is built

```
scripts/download_311.py   pulls one period from the Socrata API (standard library only, resumable)
scripts/build_db.py       cleans the CSV in chunks and loads it into SQLite, adding quality flags
sql/*.sql                 12 queries, one per question (window functions, percentiles, CTEs)
scripts/run_analysis.py   runs every query, saves results/ and draws the charts in docs/
results/*.csv             the output of each query, small enough to read on GitHub
tableau/tableau_311_2025.csv  monthly aggregate (24k rows) behind the Tableau dashboard
```

SQL techniques used: medians and 90th percentiles with `ROW_NUMBER() OVER (PARTITION BY ...)`, month-over-month change with `LAG()`, cumulative share with a running `SUM() OVER`, and correlated subqueries to pick the fastest and slowest borough.

## How to run

```bash
git clone https://github.com/PedroPato96/nyc-311-analytics.git
cd nyc-311-analytics
pip install -r requirements.txt

python scripts/download_311.py --start 2025-01-01 --end 2025-12-31   # ~157 MB, takes a while
python scripts/build_db.py                                            # builds data/nyc311.db
python scripts/run_analysis.py                                        # results/ and docs/
```

## Limitations

- `closed_date` is when the agency closed the ticket in its system, which is not always when the problem was fixed (see the 60-day closures).
- Borough comparisons do not control for the mix of detail within a problem type.
- One year of data: enough for seasonality within the year, not for trends across years.

## Next steps

- Repeat the analysis for 2023 and 2024 to separate trends from one-off years.
- Forecast weekly volume for the heating season.

## Author

**Pedro Ricardo**, IT Support Engineer moving into data analysis. Remote, UTC-3.
[GitHub](https://github.com/PedroPato96)

Data: City of New York, NYC Open Data. Code: [MIT License](LICENSE).
