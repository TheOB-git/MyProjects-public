# QualiScore

*A food quality score that compares products within their category, instead
of labelling foods as good or bad.*

Methodological prototype 0.1. First category: dark chocolate. First test on real products: Dutch breakfast cereals, December 2026.

## The problem with the current point of view

Nutri-Score starts from an assumption I do not share: that some foods are
intrinsically right and others intrinsically wrong. That is not true.
Parmigiano can be a nutritionally valid, excellent product; what makes it a
problem is the quantity in which it is eaten. There are no intrinsically
bad foods. There are wrong quantities, frequencies and contexts.

There is a second, deeper problem. Nutri-Score does not distinguish
quality *within* a category. Wine is carcinogenic, alcohol can be addictive,
everyone knows this; but there is wine made from quality raw materials and
poor wine, and a nutrient-based score treats them as the same. Parmigiani
all receive roughly the same grade, so the consumer still does not know
which one to choose. Chocolate made with cocoa paste and chocolate made
with cocoa extracts and substitutes can look similar on paper. A burger
stretched with flours, water and chicken can obtain a decent nutrient score
while being a poor product. And the reverse also happens: a product with an
excellent nutrient score can be of very poor quality, full of preservatives,
or a hydroponically grown vegetable with less flavour and fewer nutrients
than one grown in soil.

QualiScore changes the question. Not "is this food good or bad for you?",
but: **how good is this product, as a product, compared with the other
products of the same kind?** Parmigiano against parmigiano, chocolate
against chocolate, burger against burger.

## Principles

- **Intrinsic quality**, not value for money: the score is independent of
  price.
- **Independent of Nutri-Score**: nutritional profile and product quality
  are different questions, and they stay separate.
- **Food safety stays separate** too: QualiScore does not certify that a
  product is safe, and a safe product is not automatically a quality one.
- **Verifiable characteristics only**: every point must be traceable to a
  documented fact about the product.
- **Category-specific comparison**: products are compared with genuinely
  equivalent products, respecting legal denominations. Cocoa powder is not
  cocoa paste; they are different ingredients with different functions.
- **Transparent**: the consumer can open any score and see exactly where
  each point comes from. Not just a number, an evaluation sheet.
- **No sensory evaluation.** Taste is subjective: whoever dislikes
  gorgonzola will dislike even an excellent gorgonzola. In general a quality
  product is also good to eat, but the score measures documented quality,
  not personal preference. Nutri-Score does not taste either.
- **Marketing earns no points.** "Premium", "Artisan" and "Single Origin"
  on a label are claims, not evidence. A single-origin cocoa is not
  automatically better than a blend; origin is information, not a guarantee.

## Transparency is part of quality

If a producer does not communicate the quality of their products, it is
probably because they do not trust that quality themselves. Silence is
information, and it counts as a disadvantage in the score. This gives
producers every interest in communicating, and rewards those who expose
their data to verification.

Two safeguards keep this honest. First, the penalty applies to information
a producer could reasonably communicate: origin, ingredients, process.
Second, communicating a lot is not proof: claims need sources, and every
score carries a separate **Data Confidence** indicator describing how
complete and reliable the underlying information is. A 90/100 with low
confidence must never be presented as a certain result.

## The model

Five macro-dimensions, common to all foods. Inside each dimension, the
variables change with the product: cocoa paste and conching for chocolate,
milk, ageing and territory for parmigiano, meat percentage and cut for a
burger, growing method for a vegetable. One system, category protocols.

| Dimension | Weight |
| --- | --- |
| Raw material quality | 25 |
| Composition and formulation | 30 |
| Ingredient authenticity | 20 |
| Processing quality | 15 |
| Origin and traceability | 10 |

Each dimension is scored from 0 to 5: 0 absent or documented problem,
1 very low, 2 below average, 3 ordinary, 4 high, 5 excellent. The score is
the weighted sum, from 0 to 100:

```
QS = 25*(S1/5) + 30*(S2/5) + 20*(S3/5) + 15*(S4/5) + 10*(S5/5)
```

Weights are provisional and must be validated experimentally.

### Raw material quality, 25 points

Quality and characteristics of the main ingredient and of the others;
variety and documented defects where known. For chocolate: the cocoa and
the cocoa butter. Origin alone earns nothing here.

### Composition and formulation, 30 points

Probably the most important dimension for distinguishing commercially
similar products. For chocolate: percentage of cocoa paste, added cocoa
butter, quantity and type of sugars, alternative fats, substitutions,
proportions and function of each ingredient. Note that a higher headline
percentage is not automatically higher quality: a 90% chocolate is not
necessarily better than a 75% one; it may be less balanced or made from
inferior raw materials.

### Ingredient authenticity, 20 points

How far the product matches its declared identity: real cocoa butter
against other fats, cocoa paste against formulations based mainly on other
derivatives, absence of undeclared substitutions, coherence between name,
ingredients and documented characteristics. An ingredient such as lecithin
is not penalised automatically; its function in the formulation is what
matters.

One open point in version 0.1: composition and authenticity partly overlap,
for example on alternative fats. Whether that double weight is a deliberate
choice, because substitution is both a technical and an identity fact, or
whether the two dimensions should be separated more cleanly, is still to be
decided.

### Processing quality, 15 points

Where reliable information exists: for chocolate, fermentation, drying,
roasting, grinding, refining, conching, tempering. Processing should
preserve and enhance the raw material. Industrial processes are not
penalised automatically: an industrial process can be excellent.

### Origin and traceability, 10 points

Documented provenance, supply-chain traceability, variety information,
producer transparency, certifications and documentation. This is also where
the transparency principle above becomes points.

## First category: dark chocolate

Included: traditional dark chocolate, high-percentage dark chocolate,
single-origin dark chocolate, different formulations of dark chocolate.

Excluded from direct comparison: milk chocolate, white chocolate,
industrial preparations and coatings that are not equivalent, filled
products and products with additional ingredients.

There is already serious technical groundwork to build on. The
international Cacao of Excellence programme has protocols for the physical,
chemical and sensory evaluation of cocoa and chocolate, including
standardised chocolate preparation to make samples comparable. There is no
need to invent every criterion from zero.

## How it would work in practice

Imagine three bars of dark chocolate. The numbers are invented to show the
mechanism, not evaluations of real products.

- **Product A, 91/100**: documented raw materials, coherent formulation,
  high traceability.
- **Product B, 76/100**: good formulation, partial information on origin
  and processing.
- **Product C, 58/100**: less convincing formulation, substitutions,
  poorly documented raw materials.

Each result opens into its evaluation sheet: dimension by dimension, fact
by fact, with sources and Data Confidence.

## How I would validate it

Before publishing scores, an experiment:

1. Select 15 to 20 bars of dark chocolate available on the market.
2. Collect labels, technical sheets and producer information.
3. Classify ingredients and reconstruct formulations.
4. Apply the methodology to every sample.
5. Compare results with laboratory analysis and expert evaluation.
6. Check that two independent evaluators reach similar results.

The most promising part of this project is not the numeric index itself. It
is an independent database that makes genuinely equivalent products
comparable through documented criteria. The score is the synthetic
representation of that work.

## Decisions and open questions

| Decision | Status |
| --- | --- |
| Intrinsic quality, not value for money | Decided |
| Nutri-Score kept separate | Decided |
| Food safety kept separate | Decided |
| Comparison within product category | Decided |
| No sensory evaluation | Decided |
| Silence about quality counts against the producer | Decided |
| Five macro-dimensions, category-specific variables | Decided |
| Score from 0 to 100 | Proposed |
| Five weighted dimensions | Proposed |
| Data Confidence kept separate | Proposed |
| Composition/authenticity overlap | Open |
| Final weights | To validate |
| First test on real products | Next step |

## First test: Dutch breakfast cereals

[`cereals.html`](cereals.html) is an interactive test bench scoring eleven
breakfast cereals sold in Dutch supermarkets per 100 g, side by side under
the five QualiScore dimensions (raw materials 25, composition 30,
authenticity 20, processing 15, origin and traceability 10; producer silence
counts against the product; Data Confidence kept separate) and under the
updated 2023 Nutri-Score algorithm in force in the Netherlands since
1 January 2024. Each product shows both scores, its rank under each system,
the sourced label inputs read on 27 December 2026, and the specific inputs
driving any divergence between the two rankings. A new product can be scored
live from its label values. The page presents scores and ranking drivers
only, without health claims or dietary advice.

Three divergences stand out: isolated fibre and protein can lift a product
under Nutri-Score without lifting its intrinsic quality; salt can flip plain
Corn Flakes below Coco Pops; and sugar from raisins is treated differently
from added sugar. Proposals, corrections to the label data and criticism of
the weights are welcome through an
[issue](https://github.com/TheOB-git/MyProjects-public/issues).

## Why this is public, and an invitation

I publish this prototype because I want it seen, checked and discussed. If
you work on food quality, cocoa, consumer information or evaluation
methodology, and you can test the model, correct the weights, or propose a
better category protocol, I would be glad to hear from you: open an
[issue](https://github.com/TheOB-git/MyProjects-public/issues) or contact me
on [LinkedIn](https://www.linkedin.com/in/oliviero-bagnoli/). The obvious
next step is a first concrete test on real products, for example three bars
of dark chocolate from Italian supermarkets, to discover immediately
whether the criteria really distinguish quality or whether weights and
definitions need correcting.

Rights are reserved and no reuse licence is granted. If you want to build
on this methodology, let us agree on it first.

*Oliviero Bagnoli*
