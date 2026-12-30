# AJUR specific sections

## TITLE

Reliability of Molecular Toxicity Prediction on ClinTox Across Curation, Chemical Splits, and Training Repeats

## AUTHORS

Jace E. Roman\*^a^

^a^Department of Public Health, Temple University, Philadelphia, PA

Students: jace.roman@temple.edu\*

## ABSTRACT

Molecular toxicity benchmarks can be sensitive to dataset construction, evaluation design, and training variability. This retrospective study examined those factors for the ClinTox CT_TOX endpoint. An audit identified nineteen duplicated canonical structures with contradictory labels. Excluding their thirty-eight records left 1,442 molecules, including ninety-three positives. Logistic regression, random forest, and XGBoost were assessed using repeated random and scaffold-grouped cross-validation; a GINE graph network underwent five-fold nested validation.

Curation was associated with average-precision increases of 0.081 under random and 0.035 under scaffold validation. The random increase exceeded the spread across classical models; the scaffold increase did not. Chirality-aware fingerprints increased XGBoost average precision by 0.018 and 0.036, respectively. These are descriptive differences; the curation comparison also changed evaluation membership. Classical AUROC differed little between split strategies, while scaffold-grouped average precision was consistently lower.

Final XGBoost fits achieved average precision of 0.523 and 0.392 on saved random and scaffold evaluation partitions with ten positives each. Those molecules had participated in earlier development analyses, so the estimates are internal rather than independent locked-test results. At threshold 0.50, sensitivity was 0.40 and 0.60; Brier scores of 0.0704 and 0.0654 did not improve on retrospective prevalence references. Exploratory GINE repetition gave mean CPU average precision of 0.365 and 0.267 across twenty-one seeds, with substantial seed and fixed-seed MPS variability.

These findings characterize the sensitivity of one benchmark to analysis choices. They do not establish clinical safety prediction, calibrated probabilities, or superiority of a molecular representation. Stronger conclusions require evaluation independent of model development and compatible external data.

## KEYWORDS

Molecular Machine Learning; Toxicity Prediction; ClinTox; Data Curation; Scaffold Splitting; Average Precision; Reproducibility; Class Imbalance; Cheminformatics

## CONCLUSIONS

In these ClinTox experiments, dataset construction, stereochemical encoding, and splitting strategy changed measured average precision. The unadjusted random-validation curation difference exceeded the spread across the classical models studied, though that ordering did not hold under scaffold validation. When evaluation folds were held fixed on the 1,442 unambiguous molecules, removing the 38 conflicting records from training yielded smaller mean AP differences (+0.012 random, +0.021 scaffold), indicating that changing evaluation membership accounted for much of the unadjusted jump. Largest-fragment standardization of the 14 multi-fragment records changed mean AP by less than 0.004. The larger scaffold-associated chirality increment remains a descriptive observation.

Saved-partition XGBoost predictions showed ranking signal, yet evaluation molecules had appeared in earlier development analyses. These results do not establish independently validated generalization. Final probability accuracy did not exceed retrospective prevalence references by Brier score, and sensitivity at threshold 0.50 was 0.40 and 0.60.

Repeated GINE training showed wide variability in the tested implementation and environment. A single training run cannot support an architectural conclusion, and the study does not establish superiority of fingerprint or graph representations. The evidence supports explicit reporting of curation, evaluation history, metrics, and training variability. Independent evaluation on external data is needed before stronger claims about drug-development utility can be made.

## ACKNOWLEDGMENTS

This research was conducted independently by Jace E. Roman. No additional funding was requested or awarded to complete this work.

## CODE AND DATA AVAILABILITY

All datasets, split assignments, analysis notebooks, ablation scripts, and figure-generation code are archived in the project repository at https://github.com/z5rcnws7bz-eng/Ai-Drug-Discovery-ClinTox.

## REFERENCES

@@REFERENCES@@

## ABOUT STUDENT AUTHOR

Jace E. Roman is pursuing a Bachelor of Science at Temple University, with studies in Public Health and Health Professions, and expects to graduate in 2028.

## PRESS SUMMARY

Computer models are increasingly used to predict molecular properties relevant to drug development. This study examined how reliably several models predicted one public clinical-toxicity benchmark. Nineteen repeated molecular structures had contradictory labels. Excluding them changed measured performance, while including stereochemical information also changed results. Random and scaffold-grouped evaluations showed different patterns depending on the metric reported.

Repeated graph-network training produced a wide range of scores, including variation when the random seed was held fixed on one computational backend. An audit also showed that molecules used for final evaluation had appeared in earlier development analyses. The final scores therefore cannot be treated as an independent test. The models were not established as calibrated predictors of drug safety.

The study's contribution is a transparent account of how data handling, evaluation history, and repeated training affect conclusions from this benchmark. Stronger drug-development claims will require independent data and further validation.
