# When Is the Outcome Decided? Early Advantages and Final Results in My Own Competitive Matches

**DSA210 – Introduction to Data Science · Term Project · Batuhan Durak**

---

## 1. Motivation

In many competitions, people say "the first few minutes decide everything."
Is that really true, or does it just feel true afterwards?

I have my own record of **161 online team matches** (5 players vs 5 players), with **minute-by-minute data** for every match.
This lets me ask a general data science question with my own personal data:

> **How early can the final result of a match be predicted, and which early events matter most?**

I am one of the 10 players in every match, so this is also a question about myself:
*does what I do early change the result, or is it the team that matters?*

---

## 2. The Data (personal data)

The data is my own match history, downloaded with the official Riot Games developer API using my account.

| File | Rows | One row is | Main columns |
|---|---|---|---|
| `data/lol_matches.csv` | 161 | one match (my stats) | start time, duration, win, kills, deaths, assists, damage, gold |
| `data/lol_match_summary.csv` | 161 | one match (key events) | who got the **first kill**, who destroyed the **first tower**, my first death minute, **gold difference at minute 5 / 10 / 15** |
| `data/lol_timeline_minutes.csv` | 3,308 | one minute of one match | my team's gold vs enemy gold, gold difference, experience difference, my gold / level / kills / deaths so far |
| `data/lol_participants.csv` | 1,610 | one player in one match | team, win, kills, deaths, damage, gold (other players are **anonymous**, no names) |

- **Period:** April 2025 – December 2026 (most matches are from October–December 2026).
- **Cleaning:** 5 matches shorter than 5 minutes (ended early / cancelled) are removed → **156 matches** used.
- **Privacy:** no names or IDs of other players are stored in this repository.
- Collection scripts are in `src/`. An API key is needed and is **not** included.

### The only game terms you need

- **Gold:** a resource a team earns over time. More gold = stronger team. *Gold difference* = my team's gold − enemy gold.
- **First kill ("first blood"):** the first time a player from one team defeats a player from the other team.
- **Tower:** a defensive building. Destroying the enemy's towers is how a team moves toward winning.

That's all. The rest of the project is just numbers over time.

---

## 3. Hypotheses

**H1 – First kill**

- H0: Winning rate is the same whether my team or the enemy team gets the first kill.
- H1: My team wins more often when it gets the first kill.
- Test: Chi-square test of independence.

**H2 – Gold difference at minute 10**

- H0: Gold difference at minute 10 is not related to the result.
- H1: A higher gold difference at minute 10 increases the chance of winning.
- Test: Point-biserial correlation, Mann-Whitney U (wins vs losses), logistic regression.

**H3 – First tower**

- H0: Destroying the first tower is not related to the result.
- H1: The team that destroys the first tower wins more often.
- Test: Chi-square test.

**H4 – Me vs the team**

- H0: Whether *I personally* take part in the first kill does not change the result.
- H1: It does.
- Test: Chi-square test. (Does it matter *who* gets the advantage, or only *which team*?)

---

## 4. Results So Far (156 matches)

Full analysis: [`notebooks/01_eda_hypothesis_tests.ipynb`](notebooks/01_eda_hypothesis_tests.ipynb)

![Average gold difference by minute](figures/gold_diff_curve.png)

![Win rate by gold difference at minute 10](figures/winrate_by_gold10.png)

![First kill and first tower](figures/first_events_winrate.png)


| Early event | My team wins (%) | Test | p-value |
|---|---|---|---|
| My team got first kill | **58%** (vs 39% when enemy did) | Chi-square | 0.026 |
| My team destroyed first tower | **71%** (vs 25%) | Chi-square | < 0.001 |
| Ahead in gold at minute 5 | 58% (vs 32%) | correlation r = 0.28 | < 0.001 |
| Ahead in gold at minute 10 | **71%** (vs 21%) | correlation r = 0.56 | < 0.001 |
| Ahead in gold at minute 15 | 71% (vs 21%) | correlation r = 0.58 | < 0.001 |
| I took part in the first kill | 50% (vs 47%) | Chi-square | 0.86 (not significant) |

**First impressions:**

- Wins and losses already differ significantly from **minute 2**.
- The match looks largely decided **around minute 10**: prediction power jumps from minute 5 to minute 10, and barely improves by minute 15.
- It matters **which team** gets the first kill, but not whether **I** am the one involved.

- First tower has the largest effect (Cramér's V = 0.45); first kill is real but small (Cramér's V = 0.18).
- My share of my team's damage is the same in wins and losses (~20%): results are driven by **team-level** advantages.

---

## 5. Plan

1. **Exploratory Data Analysis**
   - Average gold-difference curve over time for wins vs losses.
   - Distribution of match length, outcome over the calendar (Oct–Dec activity spike).
2. **Hypothesis tests** for H1–H4 (Section 3).
3. **Machine learning: "When is it decided?"**
   - For each minute *t* = 1, 2, …, 20, train a logistic regression (and a random forest) that predicts the result using only the information available at minute *t*.
   - Plot **prediction accuracy vs minute** → the minute where the curve flattens is "when the match is decided."
   - Cross-validation, because the dataset is small.
4. **Presentation:** results and plots in this README (no downloads needed).

---

## 6. Repository Structure

```
data/        cleaned CSV files
src/         data collection and table-building scripts
notebooks/   EDA, hypothesis tests, ML
figures/     plots used in this README
```

---

## 7. Limitations

- 156 matches is a moderate sample; some tests may have low power.
- All matches come from one account, so results describe **my** matches, not all players.
- Correlation ≠ causation: a team may get the first kill *because* it is already the stronger team.
