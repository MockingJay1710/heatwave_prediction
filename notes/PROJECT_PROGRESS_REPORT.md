# Heatwave Lab — Project Progress Report

**Progress as of 13 December 2026**  
**Scope:** steps followed, decisions made, and their motivations.

## 1. Turn the long-term ambition into a first measurable objective

The project began with the ambition of anticipating heatwaves. We first narrowed
that ambition to predicting the maximum temperature of the next day in Nantes.
This gave us a clear question to investigate before defining what should count as
a heatwave, which also involves the duration of an episode, warm nights, and local
thresholds. Predicting tomorrow's maximum temperature is therefore a first step
toward the broader objective, rather than a complete heatwave prediction system.

We initially focused on Nantes alone. This made it possible to understand what
local weather information could achieve before adding the surrounding region.
The guiding decision was to increase complexity only when it answered a specific
question.

## 2. Build a historical weather record

We selected historical weather data available through Open-Meteo, using ERA5
reanalysis. This provided a consistent starting point for studying past weather
conditions. These records describe weather on a geographical grid; they are not
measurements from a single thermometer in Nantes.

We collected hourly information and used it to construct daily summaries.
Alongside temperature, we retained information about humidity, pressure, clouds,
sunshine, wind, rainfall, and soil moisture. The motivation was to describe the
conditions that influence temperature while keeping the selection physically
meaningful. Preserving the hourly archive also allowed us to revise the daily
summaries later without downloading everything again.

## 3. Establish a simple reference and a fair comparison

Our first reference assumed that tomorrow's maximum temperature would equal
today's. This persistence prediction gave us a practical standard: a more complex
model should provide a useful improvement over simply expecting little change.

We then introduced a linear regression as a simple, interpretable first model.
We trained on older observations and evaluated on later ones to respect the order
of time. We also checked that each day's inputs were matched to the actual next
calendar day, and that data preparation did not use information from the test
period. These choices were intended to make the comparisons credible.

<div style="page-break-after: always;"></div>

## 4. Use the first model's weaknesses to guide the next steps

The first analysis examined both average errors and the shapes of the predicted
temperature curves. The simple model broadly followed the weather but often
reacted late to changes and softened peaks and troughs. Its improvement over
persistence was limited. This suggested that following the general temperature
level was easier than anticipating abrupt changes.

We responded by adding recent weather history and changes from one day to the
next. The motivation was to give the model a sense of direction: whether the air
was warming, cooling, or changing in other ways. We also compared more flexible
models to investigate whether the limits came partly from the simplicity of the
initial model. Some local models produced better recorded results, giving us a
reason to continue exploring these approaches.

We subsequently reviewed how the data were prepared and how temperatures were
reported, so predictions and errors remained comparable in degrees Celsius.
The original notebook was retained as the record of this first stage.

## 5. Organize the next phase around two focused questions

We concentrated the next experiments on two questions, using XGBoost as the common
model. Within each comparison, the aim was to change the information supplied
while keeping the evaluation conditions consistent.

**Does seasonal context help?** The first experiment compared local weather alone
with the same weather plus the time of year and season. The motivation was that
similar weather observations may have different implications in winter and
summer. Tomorrow's date is already known when making the prediction, so this
context does not require knowing tomorrow's weather.

**Does the surrounding region help?** The second experiment added four locations
to the north, south, east, and west of Nantes, roughly 75–85 kilometres away.
Their weather, temperature contrasts with Nantes, and wind and pressure patterns
were intended to provide clues about conditions approaching the city.

Earlier experiments on the shorter dataset showed some improvement from adding
neighbors compared with the corresponding local model, but did not outperform
persistence. We treated this as an exploratory observation, not proof that the
approach had succeeded. Results from different datasets or evaluation periods
also cannot be compared directly.

<div style="page-break-after: always;"></div>

## 6. Extend the record and adapt collection to the API limits

We expanded the historical record to provide more examples of weather changes
and more seasonal cycles than the initial short dataset. The motivation was to
evaluate the ideas on a broader basis rather than draw conclusions from only a
few years.

Downloading every location in one run created difficulties with the API quota.
We therefore changed the collection process so that each run downloads just one
chosen location and saves its own file. Existing downloads are retained, allowing
collection to continue later without repeating completed work. A separate merge
step brings the files together after collection.

## 7. Reuse Nantes and keep the shared complete period

After collecting the four neighbors, we checked the Nantes data already available.
The hourly archive contained the information needed, but its time convention and
daily summaries did not directly match the new files.

We chose to reuse that archive instead of making another large download. We
aligned its hours to UTC, recalculated the daily summaries and wind information,
and checked the alignment against the earlier dataset. We retained the original
Nantes temperature values rather than invent a correction for the small difference
between the old and new collection settings.

For the final merge, we chose the intersection of the available complete days.
This ensured that Nantes and every neighbor had observations for the same dates,
without filling gaps with invented values. The original source files were kept.

## 8. Current position and next step

The combined dataset now contains **Nantes and four neighbors**, covering
**1 January 1941 to 29 November 2026**. Each location has **31,379 complete days**,
giving **156,895 daily records** in total. The merged file was checked for matching
dates, missing values, and duplicates, and is ready for the existing experiments.

The next step is to rerun the calendar and neighborhood comparisons on this
expanded dataset. Their previously saved results describe the earlier, shorter
record and should not be presented as results from the new merge. The project
remains an exploratory study of next-day temperature prediction using historical
data; the definition and evaluation of actual heatwave episodes remain later
stages.
