# H2 Mathematics variance pilot

The six Sampling families ask for one exact value, the unbiased estimate of the population variance. They cover raw observations, unshifted totals, shifted totals, totals after shifting and scaling, corrected coded totals, and two batches with different reference values. The first four families provide routine tasks. The two more demanding families require students to decide how to transform the given totals before applying the variance formula. These difficulty descriptions follow from the required operations. Independent teacher ratings and learner performance have yet to be measured.

## Routine worked examples

The first example in each routine family uses the same eight observations. Write the total as \(T\) and the sum of squares as \(Q\). The unbiased variance estimate is \((Q - T^2/n)/(n-1)\).

| Family | Displayed givens at case 0 | Calculation |
| --- | --- | --- |
| `6.4.variance-raw-observations` | 28, 32, 34, 36, 38, 40, 44, 48 | Compute \(T=300\) and \(Q=11544\). Then \((11544-300^2/8)/7=42\). |
| `6.4.variance-totals` | \(n=8\), \(\sum x=300\), \(\sum x^2=11544\) | Substitute the given totals to obtain \(42\). |
| `6.4.variance-shifted-totals` | \(n=8\), \(\sum(x-30)=60\), \(\sum(x-30)^2=744\) | A common shift leaves all deviations from the mean unchanged. Use the shifted totals to obtain \((744-60^2/8)/7=42\). |
| `6.4.variance-coded-totals` | \(n=8\), \(y=(x-30)/2\), \(\sum y=30\), \(\sum y^2=186\) | The coded variance estimate is \((186-30^2/8)/7=21/2\). Since \(x=30+2y\), the original estimate is \(2^2(21/2)=42\). |

For raw observations and unshifted totals, the principal contrasts use \(n\) as the divisor or leave out the squared mean term. The shifted family also offers the result of adding the shift to the variance. The scaled family offers the result of multiplying by the scale once, as well as the two basic formula errors.

## Correct both recorded totals

`6.4.variance-corrected-totals` gives the coded totals in the last row above and adds a correction to the original measurements. An observation recorded as \(x=48\) should be \(44\). In coded units, replace \(9\) by \(7\). Update \(T\) to \(30-9+7=28\) and \(Q\) to \(186-9^2+7^2=154\) while keeping \(n=8\). Use both updated totals and square the scale to obtain \(2^2(154-28^2/8)/7=32\).

| Alternative at case 0 | Decision needed to reject it |
| --- | --- |
| \(352/7\) | Updating \(T\) also changes the observation's contribution to \(Q\). |
| \(166/7\) | Updating \(Q\) also changes the observation's contribution to \(T\). |
| \(16\) | The rescaling factor for variance is \(2^2\). |

With three distractors, those alternatives contrast the three decisions added by the correction and coding. The pool also includes \(28\) from dividing by \(n\), \(42\) from using the uncorrected sample and \(8\) from leaving the corrected result in coded units.

## Combine batches reported about different origins

`6.4.variance-combined-shifted-totals` gives summaries for batch A with \(n_A=5\) and origin 24, and batch B with \(n_B=7\) and origin 30. Their coded totals \((T,Q)\) are \((6,22)\) and \((31,179)\), respectively. To use A's origin, add 6 to each of B's coded values. Therefore B's total becomes \(31+7(6)=73\) and B's square total becomes \(179+2(6)(31)+7(6)^2=803\). The combined totals are \(n=12\), \(T=79\) and \(Q=825\). Substituting gives \((825-79^2/12)/11=3659/132\).

| Alternative at case 0 | Decision needed to reject it |
| --- | --- |
| \(1043/132\) | Translate the two batches to a common origin before combining their totals. |
| \(1978/385\) | Centre the pooled observations about their overall mean to include variation between the batches. |
| \(3659/144\) | Use \(n-1\) for an unbiased variance estimate from the pooled sample. |

The remaining choices use the uncentred combined second moment, centre the combined data about A's mean, or divide only the within-batch squared deviations by \(n-2\). The last calculation estimates a common within-batch variance, a different quantity from the variance of the combined observations.

## Deterministic checks

Each renderer exposes six ordered misconception recipes, including the contrasts above. The format's bounded authoring check samples the declared case range and selects a fixed distinct subset. The renderer computes the key with exact rational arithmetic on an underlying set of observations. Tests independently recover the key from the rendered observations or summary totals, check the contrasting choices against the worked examples, and regenerate five previews from each saved template.
