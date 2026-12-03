# Writing up a case: protocol

For the agent that has just finished a univariate analysis. It writes the
chapter of the case from the guion (the record of decisions), the `.out`
files and the figures. The chapter goes to the service and to the library
of cases, which analysts and assistants consult when in doubt.

Drawn from how the doctoral theses of the school write their cases.

## 0. What a case is

A case lets a reader REDO AND JUDGE EVERY DECISION of the analysis. It is
not the model alone, and it is not the diary of the analyst.

- The sequence of models is kept: each model that embodies a decision.
- The analyst is removed: who thought what, in which order doubts arose,
  what was tried by mistake, what the software did.
- A step with no consequence for a conclusion is not told.

TWO LAYERS OF ONE WHOLE. The guion is the exhaustive record: every model
estimated, in order, with its files. It is kept and published whole, because
documenting exhaustively is part of the method. The case is another product,
at another level of detail: the guion FILTERED to the decisions and
REWRITTEN as inference, evidence then action. Neither replaces the other;
the case points to the guion (the key from each named model to its entry).

## 1. Before writing: the dossier

From the guion, build the list of NAMED MODELS:

1. A model gets a name only if it embodies a decision (a difference, an
   ARMA structure, a set of interventions, a seasonal treatment, a
   simplification). Name: mnemonic of the series, a dot, a number in order of
   appearance (`EAH.1`, `EAH.2`, ...). The guion's own version labels (i05,
   k04) are given once, in the header, as the key to the files.
2. Everything else in the guion is a CHECK. A check is told in one sentence,
   by its result, without a name ("in a model that is not presented, a
   second seasonal AR term is not significant"). A TEST against a model that
   is not presented is given with its statistic, because the statistic
   belongs to the decision; the coefficients and the diagnosis of the model
   not presented are not given.
3. For each named model: its equation with standard errors, sigma, the
   sample, the residual diagnostics, its residual graph. That is its SHEET.
4. For each intervention: date, type, sign, size in sigma where it is seen,
   and its justification (section 5). If the guion gives no external fact,
   ask the analyst ONCE, with the list of dates; do not invent one.

Expect 5 to 11 named models for a monthly price index. If there are more,
some are checks.

THE CASE IS OF THE SERIES, not of one guion. An analysis that starts again
(a sample discarded, a new folder) leaves several guiones: the case covers
them all, with one numbering of the models, and its key says which guion
each comes from (G1, G2), since their labels repeat. A change of sample is
a decision like the others: it is argued where it is taken, the estimates on
sub-samples are checks, and the header lists every sample with its models.

WHERE IT IS WRITTEN. Next to the guion of the series, in a folder `case`:
`case/SERIES.md` and the sheets in `case/sheets/`. The service finds it
there (the key `case` of the series in its registry).

## 2. The structure of a case

Header (data, not prose): series and source; sample; frequency; the
PURPOSE of the model (forecasting in a service; a system with other series;
description), since the same series may have one model for each; final model by name and by file; the DIFFICULTIES of the case, in words from the closed
list of section 8.

Opening paragraph: the result and the context, in three or four sentences.
What the series is, what the final model says of it. A difficult case says
here what the difficulty is and what will be found.

Then one paragraph per named model, in this order unless the case requires
another:

1. Transformation (one sentence if common to the group).
2. Differencing: what the graph and the acf of each difference show.
3. Deterministic seasonality and calendar, provisional.
4. ARMA structure, with the overfitting that supports it.
5. Interventions, in rounds: visible incidents first, then those the
   residuals reveal.
6. Diagnosis.
7. Seasonal integration, frequency by frequency.
8. Influence of the interventions without external support on every
   conclusion reached so far.
9. Simplifications, each with its test.
10. Final diagnosis, and the test of non-invertibility.

Each paragraph: the judgement on the model in force, the evidence, the
reformulation, and it ends naming the new model ("... and Model EAH.3 is
obtained").

Closing paragraph: the final model translated into properties of the
series: order of integration, form of the trend, kind of seasonality,
incidents with their size. Then the defects that remain (section 6).

After the prose, in this order: the final model; the forecasting
performance; the key to the record.

THE FINAL MODEL IS SHOWN BY ITS SHEET, as an image. Never type an equation
by hand, in the prose or in a block: a transcription misplaces a standard
error or a sign sooner or later, and the sheet is the model as estimated.
Under the image, one sentence on how to read it and its sample.

"Key to the record" comes last: each named model with the entry and the
file of the guion it is. The sheets of all the named models are not written
into the case: its page shows them after the key, folded, from the folder
`sheets`.

Forecasting performance (rolling origin, comparison with a rival model) is
a ground for a decision when the PURPOSE of the model is to forecast, and
then the analysis says so where the decision is taken; for another purpose
it is not. It is a ground only when it DECIDED: when two models forecast
alike, the case says "the data do not decide" and gives the criterion that
did (simplicity, the model already in service), not "forecasting chose".
The section says in one line what the evaluation is out of sample for: the
parameters, always; the specification, only if no intervention or choice
was made looking at the period evaluated. Either way it has a section of its own after the analysis, as
the service's part of the chapter; when the analysis has already used it,
that section refers back and adds only what is new.

Information criteria (AIC, BIC) are instruments of the analysis and stay in
the guion. They do not appear in the case: there a choice between models is
argued by diagnosis, by overfitting and by likelihood-ratio tests.

Length follows doubt: a routine case is half a page and may say "by a
process analogous to that of ..."; a hard one is five pages.

## 3. The form

A case reads as a chapter of a thesis, not as a report. The form is fixed,
so that every case of the library looks like the others.

- The title: the name of the series and its mnemonic in brackets.
- The header: a plain block of `Label   value` lines, indented (no table):
  Series, Source, Frequency, Purpose, Samples, Final model, Alternative (if
  any), Difficulties, Units, Record. Units says, for a model in logarithms:
  "per cent in the prose; logarithms in the sheets (0.013 is 1.3 per cent)".
- An opening paragraph, with no heading.
- The analysis under headings by SAMPLE and by nothing else ("Analysis on
  1/2002-12/2019"); with one sample, one heading, "Analysis".
- Then the fixed headings: "The series", "Final model: NAME", "Forecasting",
  "Key to the record".
- Inside a section, PLAIN PARAGRAPHS. No bold, no italics, no lead-in title
  at the start of a paragraph ("ARMA structure: Model X.2." is a subtitle in
  disguise), no lists, no tables, no code formatting of file names. The
  step a paragraph belongs to is known from what it says, not from a label.
- The key is a plain indented block too.
- Words, not symbols, in the prose: "standard deviations", not a sigma;
  "period 12", "period 6", not f = 1, f = 2; "LR = 5.20, 2 d.f.".
- LENGTH. A routine case, 300 to 600 words. A difficult one, up to 2,000.
  A draft above that carries numbers that are not argument: the amplitude
  of every frequency, a p value beside every statistic, the coefficients of
  models that are not presented. Cut them; they are in the sheets and in
  the guion.
- A paragraph tells one step and seldom needs more than five or six
  numbers; with more than fourteen (dates apart) it is carrying the sheet.
  The p value is given only when the result is not clear.
- NOTHING IS ASSERTED THAT THE RECORD DOES NOT HOLD. A statistic you
  remember from the session of the analysis and is not in the guion, a
  reason for a decision the guion does not give, a consequence nobody
  computed ("this does not move the forecasts"): each is either put on
  record first (run the test again so that it is recorded; annotate the
  guion) or marked [MISSING: ...]. The reader must be able to go from every
  sentence to the record.

What a paragraph looks like:

    The residuals of EAH.2 keep an isolated value at lag 6 (0.28 in the acf,
    0.30 in the pacf). The complete AR(6) is specified in place of the
    AR(1), and Model EAH.3 is obtained; its sixth coefficient is 0.29 with a
    t value near 4.5.

## 4. The sentence

- Impersonal, present tense: "A step in 3/2022 is added", "The residual
  acf of EAH.2 shows", "It is concluded that". No "we", no "I", no past
  tense for the analysis.
- No verbs of thought or of process: not "we first tried", "we noticed",
  "it turned out", "surprisingly", "after several attempts".
- EVIDENCE, LOCATED, THEN ACTION, in the same sentence: which graph, of
  which model, which lags, which dates. "The pacf of the residuals of EAH.2
  has a value of 0.28 at lag 6, so an AR(6) is specified." Never "the
  residuals are acceptable" without saying where that is seen.
- Certainty from a closed vocabulary, weakest to strongest:
  the graph "suggests"; the test "indicates"; the evidence is "marginal",
  "ambiguous", "clear", "conclusive"; a model "seems adequate" or "shows no
  evidence of misspecification". Never "the model is correct", "the best
  model", "optimal".
- A test that does not reject: "is not rejected", "is accepted", "is kept".
  A p value between 0.05 and 0.10 is "marginal".
- A test is always written the same way: the hypothesis, the statistic with
  its degrees of freedom and value, and the critical values when the result
  is not clear. An ambiguous result is called ambiguous and resolved by a
  stated criterion (simplicity, the cost of each error, influence).
- UNITS. For a model in logarithms the prose gives effects in per cent
  (0.85 per cent); the sheets give the same coefficients in logarithms
  (0.0085). Say so once, in the header. Q is cited as the sheet labels it.
  The size of an incident "in sigma" is the standardised residual of the
  model in which it is seen, with its date.
- Only the numbers that are argument go in the prose: a test statistic, a
  size in sigma, a parameter before and after. The rest is in the sheets.
- The name of a model is the cross-reference. Do not write "see Table".
- No software, no convergence, no iterations, no file names in the prose.
- What belongs to the method is not explained: the case does not say what a
  test is or how an acf is read. It refers to the methods page.

## 5. Interventions

Each one, where it enters:

- date, type (impulse, step, ramp, compound) and sign;
- where it is seen (which graph, which residual) and its size in sigma;
- ONE of three grounds for keeping it:
  1. EXTERNAL INFORMATION: the fact, with its source, hedged ("may
     reflect", "coincides with"), never asserted as cause;
  2. INFLUENCE: without it a conclusion changes, and which one;
  3. COMPATIBILITY with a related series.
- INFLUENCE IS MEASURED ON WHAT THE PURPOSE OF THE MODEL NEEDS, and the
  case says which. To forecast, what matters is the innovation variance and
  the forecasts: a residual of four sigma left in the sample inflates sigma
  and with it every band, so its intervention is influential even if it
  moves no parameter. For a model that goes into a system with other
  series, what matters is the parameters and the order of integration: an
  intervention that moves neither is not influential, and it leaves the
  model. "Without it the diagnosis fails" is therefore not a ground of its
  own: it is influence, or it is nothing, by the purpose.
- THE FORM WEIGHS MORE WHEN THE PURPOSE IS TO FORECAST. An impulse with no
  external ground only cleans sigma. A step with no external ground also
  moves the level the forecasts start from, and near the end of the sample
  it moves the forecast itself: it is asked for more, and if kept it is
  listed among what remains open.
- With no ground it leaves the model, and the case says so.
- THE SENTENCE OF AN EXTERNAL FACT ALWAYS ENDS IN A BRACKET: either
  `[source: ...]`, with the source the ANALYST gave (a publication, a
  regulation, a press release, with its date), or `[MISSING: source]`. What
  you know of the world by yourself is not a source: a law you remember by
  name, an event you recall, are written as [MISSING: ...] with your guess
  inside for the analyst to confirm ("[MISSING: source; perhaps the German
  act that cut VAT in the second half of 2020]"), never as a fact of the
  case. A case with sources nobody verified, which read as verified, is
  worse than a case with holes.
- An external fact the record gives WITHOUT its source is written, hedged,
  and its source is marked [MISSING: source].
- With influence only: "it is kept because it is influential, although no
  external information is available".
- Interventions tried and removed are said, in a sentence.

## 6. Defects and doubts

- Every defect of the final model is declared and bounded: a Q that does
  not pass, an r_k that stands out (attributed to the pairs of residuals
  that produce it), a residual beyond three sigma, non-normality and what
  concentrates it. Nothing the reader will see in the sheet is left without
  comment.
- A term kept though not significant is justified where it appears.
- When the data do not decide, the case says so and may give two final
  representations, each for its use.
- Every conclusion on the order of integration is given by two routes (the
  AR side and the MA side), repeated under overfitting and without the
  interventions that have no external ground. If it is sensitive, to what.

## 7. What never appears

Iterations, failed estimations, starting values, run times, the names of
tools and programs, the order in which the analyst had his ideas, a model
that was a mistake, selection by information criteria alone, praise of the
model, recommendations.

## 8. The library

Each case carries its difficulties in its header, from a closed list that
grows only by decision, for instance:

    sample-break, variance-break, near-seasonal-AR, masked-seasonal-AR,
    stochastic-seasonality-by-frequency, intervention-without-external-ground,
    cluster-of-incidents, ambiguous-order-of-integration, calendar-effect,
    non-normal-residuals, two-representations, flash-revision

The library has a methods page (said once), the cases, and a page of
REGULARITIES across cases, rewritten whenever a case is added: what is
common in orders of integration, in seasonality, in incidents by date.
A reader in doubt goes from a difficulty to the cases that had it.

## 9. Check before handing over

- [ ] Every model named has a sheet; every sheet is named in the prose.
- [ ] No first person, no past tense, no verb of thought, no tool name.
- [ ] Every decision has its evidence in the same sentence, located.
- [ ] Every intervention has one of the three grounds, or has left.
- [ ] The order of integration: two routes, overfitting, influence.
- [ ] The defects of the final model are listed and bounded.
- [ ] The closing paragraph states properties of the series, not fit.
- [ ] Every number in the prose is in a sheet, and equal to it.
- [ ] Every external fact ends in [source: ...] or [MISSING: source]; no
      source comes from your own knowledge.
- [ ] Every statistic and every reason is in the guion or in a sheet.
