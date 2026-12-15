# Writing up a case: protocol (version 2, 15 Dec 2026)

For the agent that has just finished a univariate analysis. It writes the
chapter of the case from the guion (the record of decisions), the `.out`
files and the figures. The chapter goes to the service or to the study the
model is for, and to the library of cases, which analysts and assistants
consult when in doubt.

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

THE PROTOCOL RULES THE WRITING, NOT THE ANALYSIS. No rule here is a reason
to estimate or not to estimate a model, to try or not to try an
intervention, or to choose its form. Those are decided in the analysis, by
the data and by the analyst; the case tells what was decided and on what
ground. A writer who finds that the analysis lacks something the case needs
(a test, a diagnosis, a source) marks it [MISSING: ...]; he does not bend
the analysis to fill the form.

## 1. Before writing: the dossier

The dossier is asked for AFTER the last entry of the guion, and the case is
written with it open. It gives, for each model, the list of what a reader
will see in its sheet (section 3). A case written from memory of the
analysis asserts what the sheet contradicts.

From the guion, build the list of NAMED MODELS:

1. A model gets a name only if it embodies a decision (a difference, an
   ARMA structure, a set of interventions, a seasonal treatment, a
   simplification). Name: mnemonic of the series, a dot, a number in order of
   appearance (`EAH.1`, `EAH.2`, ...). The guion's own version labels (i05,
   k04) are given once, in the header, as the key to the files.
   ONE NAME, ONE DECISION. If two things change between two consecutive
   named models, a name is missing or one of the changes is a check. An
   ARMA structure that enters the model is always a decision. In a round
   of interventions, or in the sequence of tests of seasonal integration,
   the names go to the model the round starts from and to the one it
   arrives at; the steps in between are checks. Every named model has its
   paragraph.
2. Everything else in the guion is a CHECK. A check is told in one sentence,
   by its result, without a name ("in a model that is not presented, a
   second seasonal AR term is not significant"). A TEST against a model that
   is not presented is given with its statistic, because the statistic
   belongs to the decision; the coefficients and the diagnosis of the model
   not presented are not given, except the coefficient that is the object of
   the test (the root added, the parameter restricted). A model that is the
   base of two or more tests quoted in the case, or that exists only to
   measure an influence the case reports with figures, has a name and a
   sheet.
3. For each named model: its equation with standard errors, sigma, the
   sample, the residual diagnostics, its residual graph. That is its SHEET.
4. For each intervention: date, type, sign, size in sigma where it is seen,
   and its justification (section 6). If the guion gives no external fact,
   ask the analyst ONCE, with the list of dates; do not invent one.

Expect 5 to 11 named models for a monthly price index, fewer for an annual
series. If there are more, some are checks.

NUMBERS COME FROM THE FIELDS OF THE RECORD: the statistics and the tests of
each entry, the sheets, the tables of an evaluation. Not from the free text
of a reason or of a note, which nobody checked when it was written. Where
the free text and a field disagree, the field stands and the guion is
annotated. A likelihood-ratio statistic is taken from the test on record;
it is never computed by subtracting two likelihoods as they are printed.

THE CASE IS OF THE SERIES, not of one guion. An analysis that starts again
(a sample discarded, a new folder) leaves several guiones: the case covers
them all, with one numbering of the models, and its key says which guion
each comes from (G1, G2), since their labels repeat. A change of sample is
a decision like the others: it is argued where it is taken, the estimates on
sub-samples are checks, and the header lists every sample with its models.

A SERIES MODELLED ON SEVERAL SAMPLES FOR SEVERAL USES (one window for each
system it enters) is still one case: a section for each sample, one
numbering, and before the closing a paragraph of WHAT HOLDS ACROSS THE
SAMPLES AND WHAT DOES NOT: the order of integration, the drift, the dates
and forms of the interventions, the ARMA structure. On each sample the
order of integration, the form of every intervention and the scan for new
incidents are done again; "as on the other sample" is not a reason.

RELATED SERIES (an index and its core; a total and its parts; a series and
the same series deflated; the series of one system).
- An incident they share is told in full in ONE case and referred to in the
  others by the name of the model ("the incident of 1743 described under
  ACT.3"). If the cases treat the same date differently (intervened in one
  and not in the other, permanent in one and transitory in the other), each
  says so and gives its reason.
- A sentence that rests on the case of another series ("as in the all-items
  index") is checked against that case as it stands today.
- A TWIN CASE, whose analysis follows that of a related series step by
  step, says so in its opening, tells the common steps in one sentence each
  ("by a process analogous to that of NLH.2 to NLH.4") and spends its length
  on what differs.

WHERE IT IS WRITTEN. Next to the guion of the series, in a folder `case`:
`case/SERIES.md` and the sheets in `case/sheets/`. The service finds it
there (the key `case` of the series in its registry).

## 2. The structure of a case

Header (data, not prose): series and source; sample; frequency; the
PURPOSE of the model (forecasting in a service; a system with other series;
description), since the same series may have one model for each; final
model by name and by file; the DIFFICULTIES of the case, in words from the
closed list of section 9; the version of this protocol the case was written
with.

THE PURPOSE DECIDES THE LAST SECTIONS. For forecasting: "Forecasting",
ending in "What to watch". For a system: "Handover to the system", ending
in "What reopens the case". For description: neither; the closing ends in
what reopens the case.

Opening paragraph: the result and the context, in three or four sentences.
What the series is, what the final model says of it. A difficult case says
here what the difficulty is and what will be found. No figure of the
forecasting evaluation here: the figures are given once, in their section.

Then one paragraph per named model, in this order unless the case requires
another:

1. Transformation (one sentence if common to the group), with the two
   figures that support it.
2. Differencing: what the graph and the acf of each difference show.
3. Deterministic seasonality and calendar, provisional.
4. ARMA structure, with the overfitting that supports it.
5. Interventions, in rounds: visible incidents first, then those the
   residuals reveal.
6. Diagnosis.
7. Stability: the seasonal profile and the variance over the sample
   (section 7).
8. Seasonal integration, frequency by frequency.
9. Influence of the interventions without external support on every
   conclusion reached so far.
10. Simplifications, each with its test.
11. Final diagnosis, and the test of non-invertibility.

For an annual series steps 3 and 8 do not exist: the header says
"Frequency  annual" and the case does not mention them.

Each paragraph: the judgement on the model in force, the evidence, the
reformulation, and it ends naming the new model ("... and Model EAH.3 is
obtained").

THE PARAGRAPH OF THE FINAL DIAGNOSIS IS COMPULSORY AND COMES FROM THE SHEET
OF THE FINAL MODEL: Q with its lag and its degrees of freedom; normality;
the largest value of the residual acf, with the pairs of residuals that
produce it if it is outside the band; every residual beyond three standard
deviations, with its date, and the largest one whatever its size; the
residual mean with its standard error when the model has no constant. A
model shown as an alternative (the shadow of a service, a second
representation) has the same paragraph.

Closing paragraph: the final model translated into properties of the
series: order of integration, form of the trend, kind of seasonality,
incidents with their size. And what the model IMPLIES FOR ITS USE. For
forecasting: which components are fixed and which adapt, what the rate of
change returns to and how fast. A list of the pieces of the model is not a
closing; what they mean for the path ahead is. Then the defects that remain
(section 7). EVERY NUMBER OF THE CLOSING IS OF THE FINAL MODEL: the size of
an incident is the one its sheet gives, not the one of the model in which
the incident entered.

After the prose, in this order: the final model; the section of the
purpose; the key to the record.

THE FINAL MODEL IS SHOWN BY ITS SHEET, as an image. Never type an equation
by hand, in the prose or in a block: a transcription misplaces a standard
error or a sign sooner or later, and the sheet is the model as estimated.
Under the image, one sentence on how to read it and its sample, and, when
an intervention has several coefficients, one sentence that translates
them month by month with their signs as the series moved (section 3).

"Key to the record" comes last: each named model with the entry and the
file of the guion it is, and ONE guion per label. The sheets of all the
named models are not written into the case: its page shows them after the
key, folded, from the folder `sheets`.

### Forecasting (purpose: forecasting)

Forecasting performance (rolling origin, comparison with a rival model) is
a ground for a decision when the PURPOSE of the model is to forecast, and
then the analysis says so where the decision is taken; for another purpose
it is not. It is a ground only when it DECIDED: when two models forecast
alike, the case does not write "forecasting chose", and never "the choice
is made by forecasting" beside "the two are not told apart".

THE EVALUATION IS TOLD WHOLE AND AS IT WAS COMPUTED.
- Each comparison says its window of estimation, the number of origins its
  ratios are computed on, and whether only the origins with every horizon
  were kept. The ratios quoted are those of the origins quoted: the table
  of the comparison is copied, not summarised from memory.
- Every window that was run appears, with the sign of its result, whether
  or not it has enough origins for a test, and whichever model it favours.
  "Too few origins for a test" is followed by the ratio.
- Every model shown appears in every window.
- If the record has the comparison by sub-periods, the sub-periods that do
  not favour the model chosen are told like the others.

WHEN A FORMAL TEST AND THE REST OF THE EVIDENCE DISAGREE, the case does not
write "the data do not decide": it tells the disagreement in order. What
the test asks for; whether the model which follows it and the model which
does not are both adequate, and if one is not, which and in what; how they
compare in forecasting and on the longer sample; and the reason for the
choice. If the reason is that nothing was found to change the model in
service, or that the service cannot run a term, it is said in those words,
not dressed as a criterion. The case may then give two final
representations, each for its use.

THE EFFECT OF A TERM ON THE FORECAST is a ground of its own when the
purpose is to forecast, and it has its own name, FORECAST EFFECT, never
"influence": the difference between the point forecasts of the model with
the term and without it, in standard errors of the forecast, at the
horizons of the service, and the ratio of their errors out of sample. It
is told in the paragraph of the model on which it was measured.

The section "Forecasting" ends with a paragraph, WHAT TO WATCH: for each
defect listed in the closing, the forecast errors that would show it, and
what would reopen the case. It is not a recommendation on the model; it is
the handover to whoever runs the service.
The section says in one line what the evaluation is out of sample for: the
parameters, always; the specification, only if no intervention or choice
was made looking at the period evaluated. Either way it has a section of
its own after the analysis, as the service's part of the chapter; when the
analysis has already used it, that section refers back and adds only what
is new.

### Handover to the system (purpose: a system with other series)

What the next stage takes from the model, as a plain block and two or three
sentences:

- the transformation;
- the order of integration, and whether it is the same without the
  permanent interventions;
- THE DRIFT, always: the mean of the stationary series or the residual
  mean, with its standard error, the test of adding it, and whether the
  result holds without the interventions. A drift left out with a t value
  between 1.5 and 2 is said, since in a system it decides the deterministic
  terms;
- each intervention with its date and its form (permanent or transitory),
  and which of them may be common to the other series of the system; if the
  model is handed over with and without those, what changes between the
  two versions (drift, sigma, diagnosis);
- the sample and the file;
- the defects that travel: a residual beyond three standard deviations, a
  rejection of normality and the dates that produce it.

It ends with a paragraph, WHAT REOPENS THE CASE: the source, the related
series or the result of the system that would change a decision taken
here. When one of those conditions is met, the case is reopened or
annotated with the date; it is not left saying what is no longer so.

"No permanent change of level is found" is a conclusion and has its test:
each date the record or the source points to as a possible step is tested,
or declared open here.

Information criteria (AIC, BIC) are instruments of the analysis and stay in
the guion. They do not appear in the case: there a choice between models is
argued by diagnosis, by overfitting and by likelihood-ratio tests. When the
reason on record is a difference of information criteria and nothing else,
the case says that the two models fit alike and gives the reason for the
choice that is left (simplicity, the model already in use), or marks it
[MISSING: reason].

Length follows doubt: a routine case is half a page; a hard one is five
pages.

## 3. The sheet rules

A case is read with its sheets open. Before writing the paragraph of a
model, look at its sheet (the dossier lists it) and note what a reader will
see in it: coefficients smaller than twice their standard error, bars of
the acf or pacf outside the bands, the residuals in its table, the
residual mean, runs or changes of variance in the residual plot, a sign the
external fact would not predict. A sentence about a presented model that
its sheet contradicts ("all the harmonics are significant", when two are
not; "the largest value of the residual acf is within the bands", when one
bar is out) is an error of the case, not a matter of style.

HOW MUCH OF THE LIST THE PARAGRAPH ACCOUNTS FOR.
- For the final model and for an alternative shown beside it: every item.
- For an intermediate model: what motivates the next step, and nothing the
  sheet contradicts. The rest is removed by a later model or reappears in
  the final one, where it is told.
- A BLOCK KEPT WHOLE (the harmonics of a seasonal profile, the coefficients
  of a complete AR, the coefficients of one intervention) is accounted for
  in one sentence that names the terms below twice their standard error and
  says the block is kept whole.

WHAT "THE SHEET" IS. The sheet of a model is the page drawn by the
estimation program (the image) and the text output beside it. The two give
the same model and may differ in units and in signs: the header line
"Units" says, for each, the scale of the coefficients and the sign
convention of the intervention operators, as the dossier reports them. The
prose quotes the image; the acf, the pairs and the table of residuals are
quoted from the text output. Q is written with its lag and its degrees of
freedom ("Q at lag 39, 33 d.f., is 37.5"), never as "Q(33)". "The
innovation standard deviation" is one figure, the one the image labels
so.

- A value of the residual acf outside its band is named with its lag and,
  where the `.out` allows it, attributed to the pairs of residuals that
  produce it. "At the band" is for a value inside it.
- An intervention with several coefficients is ALWAYS described month by
  month as the sheet has it (a rise in July, the fall in August and
  September), not by its net effect alone; a coefficient inside it below
  twice its standard error is said.
- A coefficient of an intervention that moves by more than one standard
  error between two named models is said where it moves.
- The prose rounds as the sheet rounds, and calls things as the sheet
  labels them.
- ONE THRESHOLD FOR THE RESIDUALS THAT ARE NAMED: three standard
  deviations, in the table of the sheet. If the analysis used another
  threshold to decide what to intervene, the case says which, once, and
  still names every residual beyond three. A threshold is never a reason by
  itself ("below the threshold, it is not intervened").

## 4. The form

A case reads as a chapter of a thesis, not as a report. The form is fixed,
so that every case of the library looks like the others.

- The title: the name of the series and its mnemonic in brackets.
- The header: a plain block of `Label   value` lines, indented (no table):
  Series, Source, Frequency, Purpose, Samples, Final model, Alternative (if
  any), Difficulties, Units, Protocol, Record. Protocol is the version of
  this protocol the case was written with, as a number: `Protocol       2`.
- UNITS. For a model in logarithms the prose gives effects in per cent
  when they are small (below ten per cent or so: 0.85 per cent) and above
  that either the exact percentage change or logarithmic points, said as
  such ("a fall of 1.95 in logarithms, 86 per cent"); never "195 per cent
  below". The line says the scale of the image and of the text output, as
  the dossier gives them.
- An opening paragraph, with no heading.
- The analysis under headings by SAMPLE and by nothing else ("Analysis on
  1/2002-12/2019"); with one sample, one heading, "Analysis".
- Then the fixed headings: "The series", "Final model: NAME", the section
  of the purpose ("Forecasting" or "Handover to the system"), "Key to the
  record".
- Inside a section, PLAIN PARAGRAPHS. No bold, no italics, no lead-in title
  at the start of a paragraph ("ARMA structure: Model X.2." is a subtitle in
  disguise), no lists, no tables, no code formatting of file names. The
  step a paragraph belongs to is known from what it says, not from a label.
  Two exceptions, both plain indented blocks: the table of a forecasting
  comparison, copied as computed, and the block of the handover.
- The key is a plain indented block too.
- Words, not symbols, in the prose: "standard deviations", not a sigma;
  "period 12", "period 6", not f = 1, f = 2; "LR = 5.20, 2 d.f.".
- LENGTH. A routine case, 300 to 600 words. A difficult one, up to 2,000;
  up to 2,500 when it has two samples or two final representations. A draft
  above that carries numbers that are not argument: the amplitude of every
  frequency, a p value beside every statistic, the coefficients of models
  that are not presented. Cut them; they are in the sheets and in the
  guion.
- A paragraph tells one step and seldom needs more than five or six
  numbers; with more than fourteen (dates and the coefficients of one
  intervention given month by month apart) it is carrying the sheet. The p
  value is given only when the result is not clear.
- NOTHING IS ASSERTED THAT THE RECORD DOES NOT HOLD. A statistic you
  remember from the session of the analysis and is not in the guion, a
  reason for a decision the guion does not give, a consequence nobody
  computed ("this does not move the forecasts"): each is either put on
  record first (run the test again so that it is recorded; annotate the
  guion) or marked [MISSING: ...]. The reader must be able to go from every
  sentence to the record. If the case corrects the record, the record is
  annotated.

What a paragraph looks like:

    The residuals of EAH.2 keep an isolated value at lag 6 (0.28 in the acf,
    0.30 in the pacf). The complete AR(6) is specified in place of the
    AR(1), and Model EAH.3 is obtained; its sixth coefficient is 0.29 with a
    t value near 4.5.

## 5. The sentence

- Impersonal, present tense: "A step in 3/2022 is added", "The residual
  acf of EAH.2 shows", "It is concluded that". No "we", no "I", no past
  tense for the analysis.
- No verbs of thought or of process: not "we first tried", "we noticed",
  "it turned out", "was found", "surprisingly", "after several attempts".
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
  A p value between 0.05 and 0.10 is "marginal". A P VALUE BELOW 0.05, OR A
  STATISTIC ABOVE ITS CRITICAL VALUE, IS A REJECTION and is written as one,
  however close; "rejected, near the critical value" if it is close. The
  same holds for Q.
- A TEST IS ALWAYS WRITTEN THE SAME WAY, in this order: what is added to
  the model or restricted in it; the hypothesis; the statistic; its
  critical value; the conclusion in terms of the series. "An MA(1) factor
  is added to EAH.7 together with a second regular difference. Its
  parameter is estimated on the unit circle, so non-invertibility is not
  rejected (statistic 0.0; critical value 1.9), and the second difference
  is not needed." Never a statistic without the hypothesis it tests and the
  direction in which it rejects. EVERY statistic has its critical value,
  not only those of unit roots; the dossier gives it. An ambiguous result
  is called ambiguous and resolved by a stated criterion (simplicity, the
  cost of each error, influence). A test whose result has no statistic on
  record ("far from one, and it does not improve the fit") is marked
  [MISSING: statistic].
- THREE TESTS HAVE THEIR OWN MOULD.
  Seasonal integration: what is added at each period; the hypothesis; the
  critical value, once; the statistic of every period that rejects in the
  round where the sequence stops, and of the first that does not; and the
  rule by which it stops, by its name in the methods page.
  The form of an intervention: the general form estimated (a step and its
  lags), the gain and whether it is distinguished from zero, the
  restriction tested with its statistic and critical value, and the form
  kept. When the restriction is rejected and the form is kept all the same,
  the reason of whoever decided, and the term goes to the defects.
  A scan over dates: the critical value holds for one date fixed
  beforehand; the largest of many statistics is not called significant by
  it.
- NO WORD OF THE WORKSHOP WITHOUT WHAT IT IS. The reader has not been in
  the analysis: "witness", "route", "goes to the boundary", "the ladder",
  "the cascade", "the calibrated threshold", "anomalous neighbour",
  "shadow", "yardstick", "window", "absorbs", "marks", "piles", "tied" mean
  nothing to him. Say what was estimated and what was tested: "a term is
  added" and "is removed", not "enters" and "leaves"; "is modelled with an
  intervention", not "is intervened"; "indicates", not "marks".
- SAY A THING ONCE. A result already told is not told again: of the later
  models it is said in one sentence that it holds ("the same in EAH.2 to
  EAH.8"), and a model gets its own sentence only when its result differs.
  The sentences saved go to the hard steps: a routine step takes a line,
  a hard one a paragraph.
- The size of an incident "in sigma" is the standardised residual of the
  model in which it is seen, with its date; that model has a sheet.
- Only the numbers that are argument go in the prose: a test statistic, a
  size in sigma, a parameter before and after. The rest is in the sheets.
- The name of a model is the cross-reference. Do not write "see Table".
- No software, no convergence, no iterations, no file names in the prose.
- What belongs to the method is not explained: the case does not say what a
  test is or how an acf is read. It refers to the methods page.

## 6. Interventions

THESE RULES SAY HOW AN INTERVENTION IS TOLD. They do not say whether an
incident is tried or which form it takes: the form is decided in the
analysis, from the data, and what a source describes is compared with it
afterwards. A source is not a condition for trying an intervention.

Each one, where it enters:

- date, type (impulse, step, ramp, compound) and sign;
- where it is seen (which graph, which residual) and its size in sigma;
- ONE of four grounds for keeping it:
  1. EXTERNAL INFORMATION: the fact, with its source, hedged ("may
     reflect", "coincides with"), never asserted as cause;
  2. INFLUENCE: without it another parameter or a test changes, and which;
  3. COMPATIBILITY with a related series;
  4. LOCATION IN THE COMPONENTS OF THE SAME SOURCE: the incident is found
     in one component of the series (one treasury, one branch, one item),
     with the share of that component in the series at that date. It
     supports the date and the form, with the source of the component in
     its bracket; it gives no cause, and the cause is written as
     [MISSING: source].
- INFLUENTIAL HAS ONE MEANING, that of the school: without the
  intervention another parameter moves by more than one standard error, or
  the result of a test changes. The case says which parameter or which
  test, and by how much. That the innovation standard deviation falls, or
  that normality is no longer rejected, is not influence: removing an
  extreme residual always does that. "It is kept because it is influential"
  is written only after that sentence.
- An intervention with no known cause that is not influential leaves the
  model, unless THE PURPOSE OF THE MODEL IS TO FORECAST. Then it may be
  kept FOR THE BANDS, since a residual of four standard deviations left in
  the sample widens every one of them, and the case says so in these
  terms: that it is not influential, that it has no known cause, and what
  keeping it does to the innovation standard deviation. It is the first
  item among the defects. Never "it is kept because it is influential" for
  such a term. In a model that goes into a system with other series it
  leaves.
- THE FORM WEIGHS MORE WHEN THE PURPOSE IS TO FORECAST. An impulse with no
  external ground only cleans sigma. A step with no external ground also
  moves the level the forecasts start from, and near the end of the sample
  it moves the forecast itself: it is asked for more (its forecast effect,
  section 2), and if kept it is listed among what remains open.
- A RESIDUAL BEYOND THREE STANDARD DEVIATIONS THAT IS NOT MODELLED has the
  same account as an intervention that leaves: the forms tried with their
  statistics, whether it moves any parameter or test, what leaving it does
  to the innovation standard deviation and to normality, and the reason it
  stays out. "No source describes a form" is not that reason. When the
  purpose is to forecast, the related series is looked at before the case
  writes that no cause is known.
- WHEN THE ANALYST DISCARDS A FORM BECAUSE IT CONTRADICTS WHAT THE SOURCE
  DESCRIBES (the step that fits the data reads a permanent change the
  source does not describe), the case says it in those words and as his
  decision, with the statistic of the form discarded; the residual that
  stays goes to the defects. It is a criterion of that analysis, with the
  series in view; it is not a rule of the case.
- AN EXTERNAL FACT THAT DOES NOT PREDICT THE FORM ESTIMATED is said: the
  date and the sign the fact predicts, and the date and the sign the sheet
  gives.
- An intervention whose presence depends on the model (modelled in one
  named model and not in another) is said where it is decided.
- With no ground it leaves the model, and the case says so.
- THE SENTENCE OF AN EXTERNAL FACT ALWAYS ENDS IN A BRACKET, and the
  bracket says where the source comes from:
  `[source: ...]` the ANALYST gave it, and the guion records it;
  `[source found, not verified: ...]` an assistant found it by searching
  and nobody opened the document;
  `[source verified by NAME, DATE: ...]` somebody opened the document and
  found the passage that supports the sentence;
  `[MISSING: source]` there is none.
  A source has its publisher, its title and its date. It is in the guion of
  the series before it is in the case. What you know of the world by
  yourself is not a source: a law you remember by name, an event you
  recall, are written as [MISSING: ...] with your guess inside for the
  analyst to confirm ("[MISSING: source; perhaps the German act that cut
  VAT in the second half of 2020]"), never as a fact of the case. A case
  with sources nobody verified, which read as verified, is worse than a
  case with holes.
- A CITATION HOLDS FOR THE SENTENCE IT WAS READ FOR. When a case is written
  again, or a source is taken from the case of a related series, the
  citation goes back to "found, not verified" until someone reads it for
  the new sentence. A verification lapses if the sentence changes.
- THE SENTENCE SEPARATES WHAT THE SOURCE SAYS FROM WHAT THE WRITER INFERS.
  No causal connective ("since", "because", "so") joins the fact of the
  source to a statement about the model inside the bracketed sentence: the
  inference has its own sentence, hedged, without a bracket.
- Every fact of the world has its bracket: also the one that justifies a
  calendar regressor, and also when it is repeated in the opening or in
  the closing, unless there it is named by its date alone.
- A reference to another record (another guion, a data file) is not a
  source: it is written "(record: ...)" and that record is in the key. The
  documentation of the project the series belongs to is cited by its
  section, as "found, not verified" unless the analyst wrote it.
- "No cause is known" needs no bracket; [MISSING: source] is for a fact
  that is stated.
- An external fact the record gives WITHOUT its source is written, hedged,
  and its source is marked [MISSING: source]; the intervention then rests
  on one of the other grounds or is listed among the defects.
- Interventions tried and removed are said, in a sentence.
- A CONSTRUCTED SERIES (built from parts, with imputations): the coverage
  and the share imputed at the dates of the incidents are said.

## 7. Defects and doubts

- Every defect of the final model is declared and bounded, WITH ITS DATES
  AND FROM THE SHEET OF THE FINAL MODEL: a Q that does not pass, an r_k
  that stands out (attributed to the pairs of residuals that produce it),
  every residual beyond three standard deviations, non-normality and what
  concentrates it. Nothing the reader will see in the sheet is left without
  comment. A list of residuals is complete above the threshold it states,
  or it is not a list.
- A FINAL MODEL THAT DOES NOT PASS Q is called PROVISIONAL in the header,
  and the case says what was tried and what remains to be tried. It is not
  presented as adequate.
- A term kept though not significant is justified where it appears.
- STABILITY has its own paragraph, on the final model.
  The seasonal profile: the date tested and how it was chosen; what is
  estimated on each part; the joint statistic with its degrees of freedom
  and critical value; which coefficients move. A test that rejects is told
  even when the model is kept, with the reason.
  The variance: the residual standard deviation by parts of the sample
  when their ratio of variances exceeds two, and what it means for the
  bands; the runs of residuals of one sign and where they are; the share
  of residuals beyond two standard deviations when it is concentrated in
  one part.
  A decision on the sample taken by these tests has its paragraph where it
  is taken; if it is left to a later test, the case comes back to it with
  the result.
- WHAT WAS NOT EXAMINED is said, in one paragraph before the defects: the
  overfitting, the stability of the profile or of the variance, a date the
  record marks to be revised. With what would settle it. "It is not tested"
  beside a statistic on record that tests it is an error of the case.
- THE ORDER OF INTEGRATION IS TESTED ON THE FINAL MODEL AND TOLD ONCE, in
  full, on the autoregressive side and on the moving-average side, each in
  the mould of a test; once for each sample and for each final
  representation, and not before: an earlier paragraph does not anticipate
  it. That the result is the same in the earlier models, under overfitting
  and without the interventions that have no known cause is said in one
  sentence, with the statistics in brackets, only if the record has them.
  An earlier model gets its own sentence only if its result differs. If the
  conclusion is sensitive, to what. WHEN A SIDE CANNOT BE TESTED AS IT
  STANDS (the autoregressive operator has no real positive root), the case
  says so and gives the test on the model with one more autoregressive
  term, with the root added.

## 8. What never appears

Iterations, failed estimations, starting values, run times, the names of
tools and programs, the order in which the analyst had his ideas, a model
that was a mistake, selection by information criteria alone, praise of the
model, recommendations.

A model the analysis abandoned for a rule of the method, and not by
mistake, is a decision: it is told, with the rule.

## 9. The library

Each case carries its difficulties in its header, from a closed list that
grows only by decision:

    sample-break, variance-break, seasonal-profile-break, near-seasonal-AR,
    masked-seasonal-AR, stochastic-seasonality-by-frequency,
    intervention-without-external-ground, cluster-of-incidents,
    ambiguous-order-of-integration, ambiguous-drift, calendar-effect,
    non-normal-residuals, two-representations, flash-revision,
    incidents-located-in-the-source, structure-depends-on-sample,
    provisional-model

AT MOST THREE, those that organise the case and that its opening names;
each has its sentence in the analysis and, if it remains, among the
defects. A difficulty that is not in the list is written
"proposed: its-name" and counts among the three; it enters the list by
decision of whoever keeps the library.

The library has a methods page (said once: the tests and their critical
values, the threshold used to scan residuals, the rule by which the
sequence of seasonal tests stops), the cases, and a page of REGULARITIES
across cases, rewritten whenever a case is added: what is common in orders
of integration, in seasonality, in incidents by date. For a group of
related series it carries the table of their incidents: date by series,
with modelled, residual or not visible in each. A reader in doubt goes
from a difficulty to the cases that had it.

## 10. Check before handing over

- [ ] The dossier was asked for after the last entry of the guion.
- [ ] Every model named has a sheet and a paragraph; every sheet is named
      in the prose.
- [ ] No first person, no past tense, no verb of thought, no tool name, no
      word of the workshop.
- [ ] Every decision has its evidence in the same sentence, located.
- [ ] Every intervention has one of the four grounds, or has left; every
      residual beyond three standard deviations left in the final model
      has its account.
- [ ] The order of integration: on the final model, both sides, once.
- [ ] Each paragraph was written with the dossier's list of its sheet in
      view, and nothing in it is contradicted by the sheet.
- [ ] The paragraph of the final diagnosis is there, and the alternative's.
- [ ] Stability: told, or listed as not examined.
- [ ] "Influential" only with the parameter or the test that moves.
- [ ] No test without what was added, its hypothesis and its critical
      value; no rejection called marginal.
- [ ] The closing says what the model implies for its use; the section of
      the purpose ends with what to watch or with what reopens the case.
- [ ] Forecasting: every window run, with its origins and its sign; the
      table as computed.
- [ ] Handover: the drift, with its standard error.
- [ ] The defects of the final model are listed with their dates and
      bounded.
- [ ] The closing paragraph states properties of the series, not fit, and
      its numbers are those of the final model.
- [ ] Every number about a presented model is in its sheet, and equal to it;
      every other number is the statistic of a test and is in a field of
      the guion.
- [ ] Every external fact ends in a bracket that says who gave the source
      and whether it was read; no source comes from your own knowledge.
- [ ] Every statistic and every reason is in the guion or in a sheet.
- [ ] The header says the version of the protocol; at most three
      difficulties.
