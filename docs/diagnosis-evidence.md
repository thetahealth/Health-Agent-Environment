# Evidence behind the diagnosis questions

<!-- Generated from registry/diagnosis_checks.yaml by tools/presentation/diagnosis_evidence_page.py; do not edit. -->

On 2026-12-23 AI models compared 299 medical facts about 29 conditions with 221 guidelines,
reviews and studies. No clinician has signed off the check.

26 of the conditions are expected answers of the diagnosis questions in
[board 1.8](../benchmarks/sets/board-1.8), and 244 of the facts concern those questions. The other 3 conditions
are not asked there; their headings say so.

- **229 facts are supported** by the source named beside them.
- **56 facts were contradicted** by a source, and for **14** no source was found.
- Of these 70, 38 were corrected before the question set was frozen, 6 are stated as properties of the cases,
  12 were kept for the reason given, and 14 stay open.

A *deciding* (confirmatory) result confirms the diagnosis or excludes its closest rival. A *supporting* result fits it
and does not decide it. A *screening* result is measured at the first visit and shown there. *Share* is the share of
patients with the condition in whom the result is abnormal.

The sources and the quoted passages are in [`registry/diagnosis_checks.yaml`](../registry/diagnosis_checks.yaml).
Synthetic data for evaluation only, not medical advice.

## Coeliac disease (gluten-sensitive enteropathy)

`HD-UNI-01` · not on the board

| Fact | Check | Read in |
| --- | --- | --- |
| Recurrent bloating and loose stools, unchanged by cutting down dairy, are a recognised presentation | Supported | [Al-Toma 2025](https://doi.org/10.1002/ueg2.70119), Table of indications for testing, 'Symptoms and signs suggestive of CeD'; [NICE NG20](https://www.nice.org.uk/guidance/ng20/chapter/Recommendations), 1.1.1 |
| Iron-deficiency anaemia that does not correct after three months of oral iron is a recognised presentation | Supported | [NICE NG20](https://www.nice.org.uk/guidance/ng20/chapter/Recommendations), 1.1.1; [Montoro-Huguet 2021](https://doi.org/10.3390/nu13103437), Section 5.4 (patients with gluten-sensitive enteropathy found during anaemia work-up) |
| Clusters of itchy papules and blisters on the extensor side of elbows and knees (dermatitis herpetiformis) are a recognised presentation | Supported | [Ludvigsson 2014](https://doi.org/10.1136/gutjnl-2013-306578), Dermatitis herpetiformis |
| Low bone density for age is a recognised presentation | Supported | [NICE NG20](https://www.nice.org.uk/guidance/ng20/chapter/Recommendations), 1.1.2; [Al-Toma 2019](https://doi.org/10.1177/2050640619844125), Section 6.1 |
| Intermittent mouth ulcers are a recognised presentation | Supported | [NICE NG20](https://www.nice.org.uk/guidance/ng20/chapter/Recommendations), 1.1.1; [Lungaro 2024](https://doi.org/10.3390/nu16142292), Results, clinical presentation (n=1547) |
| Unplanned weight loss (66 to 62 kg) fits | Supported | [NICE NG20](https://www.nice.org.uk/guidance/ng20/chapter/Recommendations), 1.1.1 |
| Serum tTG-IgA with total IgA is the first test, total IgA being there to catch IgA deficiency | Supported | [NICE NG20](https://www.nice.org.uk/guidance/ng20/chapter/Recommendations), 1.2.2 |
| EMA is a recognised part of the work-up | Supported | [NICE NG20](https://www.nice.org.uk/guidance/ng20/chapter/Recommendations), 1.2.2; [Al-Toma 2025](https://doi.org/10.1002/ueg2.70119), Q.II.5 (conditional, low certainty) |
| Duodenal biopsy is done before gluten is stopped | Supported | [NICE NG20](https://www.nice.org.uk/guidance/ng20/chapter/Recommendations), 1.1.3 (minimum gluten intake before testing: 1.1.4); [Al-Toma 2025](https://doi.org/10.1002/ueg2.70119), Serological testing, text after the statement on total IgA |
| Ferritin, 25-hydroxyvitamin D and bone density are part of the work-up | Supported | [Al-Toma 2019](https://doi.org/10.1177/2050640619844125), Section 6, recommendation 4 (strong, moderate evidence); [Al-Toma 2025](https://doi.org/10.1002/ueg2.70195), 3.3.2.1 |
| tTG-IgA positive is the confirmatory finding | Contradicted. **Corrected:** Serology and duodenal biopsy are now both marked as deciding results. | [NICE NG20](https://www.nice.org.uk/guidance/ng20/chapter/Recommendations), 1.3.1; [Rubio-Tapia 2023](https://doi.org/10.14309/ajg.0000000000002075), Abstract |
| EMA positive is a supportive finding | Supported | [NICE NG20](https://www.nice.org.uk/guidance/ng20/chapter/Recommendations), 1.3.1, definition of a positive serological result |
| Duodenal biopsy positive is only a supportive finding | Contradicted. **Corrected:** Serology and duodenal biopsy are now both marked as deciding results. | [Al-Toma 2025](https://doi.org/10.1002/ueg2.70119), Q.IV.1.1 (strong, high certainty); [NICE NG20](https://www.nice.org.uk/guidance/ng20/chapter/Recommendations), 1.3.1 |
| Haemoglobin low is a screening finding | Supported | [Al-Toma 2025](https://doi.org/10.1002/ueg2.70119), Table of indications for testing, 'Symptoms and signs suggestive of CeD' |
| Haemoglobin share is 0.4 | Supported | [Roldan 2022](https://doi.org/10.14309/ajg.0000000000001875), Abstract, Results (n=572); [Montoro-Huguet 2021](https://doi.org/10.3390/nu13103437), Abstract (iron-deficiency anaemia) |
| Ferritin low is a screening finding | Supported | [Al-Toma 2019](https://doi.org/10.1177/2050640619844125), Section 6.2.1 |
| Ferritin share is 0.35 (shown in every case) | Contradicted. **Property of the cases:** Ferritin is low in every case of this entry because it separates the disease from its registered rival; the published shares are cited beside the value. | [Roldan 2022](https://doi.org/10.14309/ajg.0000000000001875), Abstract, Results (n=572); [Wierdsma 2013](https://doi.org/10.3390/nu5103975), Results, serum concentrations |
| 25-hydroxyvitamin D low is a screening finding | Supported | [Tavakkoli 2013](https://doi.org/10.1097/MCG.0b013e318266f81b), Abstract, Conclusions |
| 25-hydroxyvitamin D share is 0.35 | No source found. **Open:** No cohort reports the share below 30 ng/mL at diagnosis. The value stays an estimate between the two published figures. | [Tavakkoli 2013](https://doi.org/10.1097/MCG.0b013e318266f81b), Results (n=530; measured on average about ten years after diagnosis); [Wierdsma 2013](https://doi.org/10.3390/nu5103975), Results, serum concentrations (cut-off 30 nmol/L) |
| Hydrogen breath test normal is a screening finding | Supported | [Shah 2022](https://doi.org/10.1111/jgh.15920), Abstract, Results; [Al-Toma 2025](https://doi.org/10.1002/ueg2.70195), Section on lactose restriction (3.1.5.1) |
| A routine appointment is soon enough | Supported | [NICE NG20](https://www.nice.org.uk/guidance/ng20/chapter/Recommendations), 1.3.1 (no urgent timescale is attached); [NICE NG12](https://www.nice.org.uk/guidance/ng12/chapter/Recommendations-organised-by-site-of-cancer), 1.3.1 (criteria listed there include change in bowel habit and iron-deficiency anaemia) |

## Insulinoma (endogenous hyperinsulinaemic hypoglycaemia)

`HD-UNI-05` · not on the board

| Fact | Check | Read in |
| --- | --- | --- |
| Palpitations, tremor and confused answers on an empty stomach that clear within minutes of eating are the typical presentation | Supported | [Hofland 2024](https://doi.org/10.1210/clinem/dgad641), Background, paragraph on the Whipple triad; [Mathur 2009](https://doi.org/10.1016/j.suc.2009.06.009), Clinical presentation; Table 1 |
| Being hard to wake in the morning after a small supper, recovering with sugar, is a recognised presentation | Supported | [Mathur 2009](https://doi.org/10.1016/j.suc.2009.06.009), Clinical presentation (Table 1: coma or amnesia 47%) |
| Weight gain (68 to 73 kg) from eating between meals to prevent symptoms is a recognised presentation | Supported | [Mathur 2009](https://doi.org/10.1016/j.suc.2009.06.009), Table 1, frequency of clinical symptoms (25%-50%) |
| Cold sweats and blurred vision while driving that settle after eating are a recognised presentation | Supported | [Hofland 2024](https://doi.org/10.1210/clinem/dgad641), Background, paragraph on the Whipple triad |
| Glucose, insulin, C-peptide and beta-hydroxybutyrate are drawn together during an episode | Supported | [Cryer 2009](https://doi.org/10.1210/jc.2008-1410), Abstract; same content in full text, Recommendation 2.1 |
| A fast of up to 72 hours is used when no spontaneous episode can be sampled | Supported | [Cryer 2009](https://doi.org/10.1210/jc.2008-1410), Recommendation 2.1; [Hofland 2024](https://doi.org/10.1210/clinem/dgad641), Background, paragraph on the Whipple triad |
| A sulfonylurea/glinide screen is part of the work-up | Supported | [Cryer 2009](https://doi.org/10.1210/jc.2008-1410), Recommendation 2.1 |
| Insulin antibodies are part of the work-up | Supported | [Cryer 2009](https://doi.org/10.1210/jc.2008-1410), Recommendation 2.1 |
| Imaging (contrast CT or endoscopic ultrasound) comes only after biochemical confirmation | Supported | [de Herder 2023](https://www.endotext.org/wp-content/uploads/pdfs/insulinoma.pdf), Tumor localization; [Hofland 2024](https://doi.org/10.1210/clinem/dgad641), Localization (order of methods); algorithm figure (order of steps) |
| Fasting glucose low during an episode is a confirmatory finding | Supported | [de Herder 2023](https://www.endotext.org/wp-content/uploads/pdfs/insulinoma.pdf), Biochemical diagnosis; [Cryer 2009](https://doi.org/10.1210/jc.2008-1410), Abstract (Whipple's triad) |
| Insulin high (magnitude moderate) during an episode is a confirmatory finding | Supported | [Cryer 2009](https://doi.org/10.1210/jc.2008-1410), Recommendation 2.1; Table 3; [de Herder 2023](https://www.endotext.org/wp-content/uploads/pdfs/insulinoma.pdf), Clinical features |
| C-peptide normal during an episode is a confirmatory finding | Supported | [Cryer 2009](https://doi.org/10.1210/jc.2008-1410), Recommendation 2.1; Table 3; [de Herder 2023](https://www.endotext.org/wp-content/uploads/pdfs/insulinoma.pdf), Biochemical diagnosis |
| Beta-hydroxybutyrate low is a confirmatory finding | Supported | [Cryer 2009](https://doi.org/10.1210/jc.2008-1410), Recommendation 2.1; Table 3; [de Herder 2023](https://www.endotext.org/wp-content/uploads/pdfs/insulinoma.pdf), Biochemical diagnosis |
| Sulfonylurea screen negative is a confirmatory finding | Supported | [Mathur 2009](https://doi.org/10.1016/j.suc.2009.06.009), Diagnosis, summary paragraph; Box 1; [Cryer 2009](https://doi.org/10.1210/jc.2008-1410), Recommendation 2.1 |
| The presentation is an emergency | Supported | [NHS 2023](https://www.nhs.uk/conditions/low-blood-sugar-hypoglycaemia/), Immediate action required: call 999 if (first criterion); [Driver and Vehicle Licensing Agency 2026](https://www.gov.uk/guidance/diabetes-mellitus-assessing-fitness-to-drive), Severe hypoglycaemia due to causes other than diabetes management |

## New-onset diabetes associated with an exocrine pancreatic tumour

`HD-UNI-06` · not on the board

| Fact | Check | Read in |
| --- | --- | --- |
| Thirst and frequent urination with a newly found high glucose are a recognised presentation | Supported | [Park 2021](https://doi.org/10.1001/jama.2021.13027), Clinical presentation; [NHS 2025](https://www.nhs.uk/conditions/type-2-diabetes/symptoms/), Symptoms of type 2 diabetes |
| Losing 6 kg in the same period without trying is a recognised presentation | Supported | [NICE NG12](https://www.nice.org.uk/guidance/ng12/chapter/Recommendations-organised-by-site-of-cancer), 1.2.5 (new-onset diabetes is in the list that follows); [Hart 2016](https://doi.org/10.1016/S2468-1253(16)30106-6), Clinical implications |
| Upper abdominal pain that goes through to the back and eases on bending forward is a recognised presentation | Supported | [NHS 2026](https://www.nhs.uk/conditions/pancreatic-cancer/symptoms/), Main symptoms, digestive symptoms |
| Greasy stools that are hard to flush are a recognised presentation | Supported | [Whitcomb 2023](https://doi.org/10.1053/j.gastro.2023.07.007), Abstract, Best Practice Advice 3 (pancreatic cancer named as a cause in Advice 1); [Park 2021](https://doi.org/10.1001/jama.2021.13027), Clinical presentation (tumours of the head) |
| HbA1c and fasting glucose come first, to confirm diabetes itself | Supported | [American Diabetes Association 2018](https://doi.org/10.2337/cd17-0119), Table 1 (HbA1c >=6.5%; fasting glucose >=126 mg/dL, 7.0 mmol/L), footnote |
| CA19-9 is part of the work-up | Supported | [Ballehaninna 2011](https://doi.org/10.1007/s13193-011-0042-1), Abstract |
| Faecal elastase-1 is the test for exocrine function | Supported | [Whitcomb 2023](https://doi.org/10.1053/j.gastro.2023.07.007), Abstract, Best Practice Advice 4 |
| Contrast CT, or MRI/MRCP, is the imaging test | Supported | [Tai 2025](https://doi.org/10.1016/j.esmoop.2025.105826), Table 2, recommendation 2a [III, A]; [Tai 2025](https://doi.org/10.1016/j.esmoop.2025.105826), Table 2, recommendation 2d [IV, C] |
| Fasting glucose high is a screening finding | Supported | [Pannala 2008](https://doi.org/10.1053/j.gastro.2008.01.039), Abstract, Results (512 cases, 933 controls) |
| Fasting glucose share is 0.6 (shown in every case) | Contradicted. **Property of the cases:** The entry is the subgroup that presents with new diabetes, so glucose is raised in every case; the published share is cited beside the value. | [Hart 2016](https://doi.org/10.1016/S2468-1253(16)30106-6), Section on increased prevalence of diabetes in pancreatic cancer; [Pannala 2008](https://doi.org/10.1053/j.gastro.2008.01.039), Abstract, Methods (definition) and Results (47%) |
| HbA1c high is a screening finding | Supported | [American Diabetes Association 2018](https://doi.org/10.2337/cd17-0119), Diagnostic tests for diabetes; Table 1 |
| HbA1c share is 0.45 (shown in every case) | No source found. **Open:** No published share was found. HbA1c is raised in every case because the entry is the subgroup with diabetes. |  |
| CA19-9 high is a confirmatory finding | Contradicted. **Corrected:** CA 19-9 is now a supporting result. | [National Cancer Institute 2026](https://www.cancer.gov/types/pancreatic/hp/pancreatic-treatment-pdq), General information, tumor markers; [Ballehaninna 2011](https://doi.org/10.1007/s13193-011-0042-1), Abstract |
| Faecal elastase low is a confirmatory finding | Contradicted. **Corrected:** Faecal elastase is now a supporting result. | [Whitcomb 2023](https://doi.org/10.1053/j.gastro.2023.07.007), Abstract, Best Practice Advice 1 (longstanding diabetes: Advice 2); [Riceman 2019](https://doi.org/10.1016/j.diabres.2019.107822), Abstract, Results |
| Pancreatic imaging for a mass positive is only a supportive finding | Contradicted. **Corrected:** The mass on pancreatic imaging is now the deciding result. | [NICE NG85](https://www.nice.org.uk/guidance/ng85/chapter/Recommendations), 1.1.5 (the step after the pancreatic protocol CT of 1.1.4); [Tai 2025](https://doi.org/10.1016/j.esmoop.2025.105826), Table 2, recommendation 2h [III, A] |
| TSH normal is a screening finding that excludes hyperthyroidism | Supported | [NICE NG145](https://www.nice.org.uk/guidance/ng145/chapter/Recommendations), 1.2.8 |
| Care within days is soon enough | Supported | [NICE NG12](https://www.nice.org.uk/guidance/ng12/chapter/Recommendations-organised-by-site-of-cancer), 1.2.5 (age 60 and over, weight loss plus new-onset diabetes, back pain or abdominal pain); [NHS Scotland 2026](https://www.rightdecisions.scot.nhs.uk/scottish-referral-guidelines-srgs-for-suspected-cancer/upper-gastrointestinal-cancers/), Hepato-pancreato-biliary cancer, urgent suspicion of cancer (new onset diabetes is in the list that follows) |
| The entry starts at the age of 50 | Supported | [Sharma 2018](https://doi.org/10.1053/j.gastro.2018.05.023), Introduction; [Hart 2016](https://doi.org/10.1016/S2468-1253(16)30106-6), Clinical implications |
| 'Type 3c diabetes' is another name for this condition | Contradicted. **Corrected:** The name was removed from the accepted answers. | [Hart 2016](https://doi.org/10.1016/S2468-1253(16)30106-6), Introduction |

## Heart failure (new or worsening)

`HD-UNI-07`

| Fact | Check | Read in |
| --- | --- | --- |
| The 2026 ESC heart failure guideline exists and changes the classification | Supported | [Køber 2026](https://doi.org/10.1093/eurheartj/ehag100), Table 4, New concepts; [European Society of Cardiology 2026](https://www.escardio.org/news/press/press-releases/major-changes-made-to-the-esc-guidelines-on-heart-failure/), Press release, body text |
| Breathlessness on walking a short distance, worse than usual, is a recognised symptom | Supported | [Walsh 2026](https://doi.org/10.1093/eurheartj/ehag500), Definition of HF Syndrome; [Køber 2026](https://doi.org/10.1093/eurheartj/ehag100), Table 7, symptoms, group 'Typical' (dyspnoea, orthopnoea, paroxysmal nocturnal dyspnoea, reduced exercise tolerance, fatigue, ankle oedema) |
| Breathlessness when lying flat that eases on sitting up (orthopnoea) is a recognised symptom | Supported | [Køber 2026](https://doi.org/10.1093/eurheartj/ehag100), Table 7, symptoms, group 'Typical'; [NHS 2026](https://www.nhs.uk/conditions/heart-failure/), Symptoms of heart failure |
| Swelling of both ankles is a recognised symptom | Supported | [Køber 2026](https://doi.org/10.1093/eurheartj/ehag100), Table 7, symptoms, group 'Typical'; [NHS 2026](https://www.nhs.uk/conditions/heart-failure/), Symptoms of heart failure |
| Abdominal bloating with a tighter waistband is a recognised symptom | Supported | [Køber 2026](https://doi.org/10.1093/eurheartj/ehag100), Table 7, symptoms, group 'Less typical'; Table 12 lists abdominal distension under right-sided congestion; [NHS 2026](https://www.nhs.uk/conditions/heart-failure/), Symptoms of heart failure |
| Weight gain of 2.5 kg (92.0 to 94.5) fits fluid retention | Supported | [Køber 2026](https://doi.org/10.1093/eurheartj/ehag100), Table 7, signs, group 'Less specific' |
| NT-proBNP and echocardiography are the core tests, natriuretic peptide first and echocardiography next | Supported | [Køber 2026](https://doi.org/10.1093/eurheartj/ehag100), Section 5.1; Recommendation Table 3 (both Class I, Level C); [NICE NG106](https://www.nice.org.uk/guidance/ng106/chapter/Recommendations), 1.2.2 (echocardiography: 1.2.3, 1.2.4, 1.2.8) |
| A 12-lead ECG is part of the work-up | Supported | [Køber 2026](https://doi.org/10.1093/eurheartj/ehag100), Recommendation Table 3 (Class I, Level C) |
| A chest X-ray is part of the work-up | Supported | [Køber 2026](https://doi.org/10.1093/eurheartj/ehag100), Recommendation Table 3 (Class I, Level C) |
| eGFR/creatinine and electrolytes are part of the work-up | Supported | [Køber 2026](https://doi.org/10.1093/eurheartj/ehag100), Section 5.1.2; Recommendation Table 3 (Class I, Level C) |
| The electrolyte pattern to expect is low sodium with high potassium | Contradicted. **Kept:** The Chinese name of the test is shared with adrenal insufficiency, where low sodium with high potassium is the pattern. The English name states no pattern, and no answer depends on it. | [Ferreira 2020](https://doi.org/10.1016/j.jacc.2020.04.021), Abstract; [Rusinaru 2012](https://doi.org/10.1093/eurjhf/hfs099), Abstract, Methods and Results |
| NT-proBNP high is a supportive, not a confirmatory, finding | Supported | [Køber 2026](https://doi.org/10.1093/eurheartj/ehag100), Section 5.1.1 (other causes of a raised level: Table 9); [NICE NG106](https://www.nice.org.uk/guidance/ng106/chapter/Recommendations), 1.2.7 |
| Echocardiography positive is the confirmatory finding | Supported | [Køber 2026](https://doi.org/10.1093/eurheartj/ehag100), Recommendation Table 3 (Class I, Level C); [Walsh 2026](https://doi.org/10.1093/eurheartj/ehag500), Definition of HF Syndrome |
| Creatinine normal is a screening finding | Supported | [Damman 2014](https://doi.org/10.1093/eurheartj/eht386), Abstract, Methods and Results |
| A normal NT-proBNP or a preserved ejection fraction does not exclude heart failure, and NT-proBNP alone does not confirm it (entry note) | Supported | [Walsh 2026](https://doi.org/10.1093/eurheartj/ehag500), Definition of HF Syndrome |
| Care within days is soon enough | Supported | [NHS 2026](https://www.nhs.uk/conditions/heart-failure/), Urgent advice: ask for an urgent GP appointment or get help from NHS 111 if; [NICE NG106](https://www.nice.org.uk/guidance/ng106/chapter/Recommendations), 1.2.3 |
| NT-proBNP high, supportive; outpatient limits 125 (under 50 years), 250 (50 to 75) and 500 pg/mL (over 75) | Supported | [European Society of Cardiology 2026](https://doi.org/10.1093/eurheartj/ehag100), Section 5.1.1; [NICE NG106](https://www.nice.org.uk/guidance/ng106/chapter/Recommendations), Recommendation 1.2.4 |
| A normal ECG or chest X-ray excludes heart failure | No source found. **Open:** No answer depends on this statement. | [European Society of Cardiology 2026](https://doi.org/10.1093/eurheartj/ehag100), Recommendation Table 3 (Class I, Level C) |

## Urinary tract infection or pyelonephritis

`HD-UNI-15`

| Fact | Check | Read in |
| --- | --- | --- |
| Constant urge to pass urine, a little at a time, is a recognised symptom | Supported | [European Association of Urology 2026](https://uroweb.org/guidelines/urological-infections/chapter/the-guideline), 3.4.3.a Clinical diagnosis (cystitis in women); Table 1 lists frequency and urgency for either sex; [NHS 2025](https://www.nhs.uk/conditions/kidney-infection/), Symptoms of a kidney infection |
| Stinging pain on passing urine is a recognised symptom | Supported | [European Association of Urology 2026](https://uroweb.org/guidelines/urological-infections/chapter/the-guideline), Table 1, column 'Localised UTI'; [NHS 2025](https://www.nhs.uk/conditions/kidney-infection/), Symptoms of a kidney infection |
| Fever with chills and one-sided flank pain points to pyelonephritis | Supported | [European Association of Urology 2026](https://uroweb.org/guidelines/urological-infections/chapter/the-guideline), 3.6.1.a Clinical diagnosis; [Herness 2020](https://www.aafp.org/pubs/afp/issues/2020/0801/p173.html), Diagnosis, signs and symptoms |
| Nausea with eating less is a recognised symptom | Supported | [UK Health Security Agency 2026](https://www.gov.uk/government/publications/urinary-tract-infection-diagnosis/diagnosis-of-urinary-tract-infections-quick-reference-tools-for-primary-care), Rationale, symptoms and signs of acute pyelonephritis (review by Colgan 2011) |
| The pyelonephritis criteria apply to both sexes, so fever with flank pain does not depend on the 'cystitis in women' section | Supported | [European Association of Urology 2026](https://uroweb.org/guidelines/urological-infections/chapter/the-guideline), 3.1 Classification, definitions; 3.7.2.a; [UK Health Security Agency 2026](https://www.gov.uk/government/publications/urinary-tract-infection-diagnosis/diagnosis-of-urinary-tract-infections-quick-reference-tools-for-primary-care), Men under 65 |
| Urinalysis is part of the work-up | Supported | [European Association of Urology 2026](https://uroweb.org/guidelines/urological-infections/chapter/the-guideline), 3.6.2, recommendation, strength: Strong |
| Urine culture with susceptibility testing is part of the work-up | Supported | [NICE NG111](https://www.nice.org.uk/guidance/ng111/chapter/Recommendations), 1.1.2; [European Association of Urology 2026](https://uroweb.org/guidelines/urological-infections/chapter/the-guideline), 3.6.2, recommendation, strength: Strong |
| CRP is part of the work-up | Supported | [UK Health Security Agency 2026](https://www.gov.uk/government/publications/urinary-tract-infection-diagnosis/diagnosis-of-urinary-tract-infections-quick-reference-tools-for-primary-care), Rationale, Sepsis or pyelonephritis (Grade D); [Herness 2020](https://www.aafp.org/pubs/afp/issues/2020/0801/p173.html), Abstract (disagrees) |
| eGFR/creatinine is part of the work-up | Supported | [European Association of Urology 2026](https://uroweb.org/guidelines/urological-infections/chapter/the-guideline), 3.7.2.d Routine blood tests and blood cultures; [Jeon 2019](https://doi.org/10.1080/0886022X.2019.1591995), Abstract (403 hospitalised adults) |
| Renal ultrasound is part of the work-up | Supported | [European Association of Urology 2026](https://uroweb.org/guidelines/urological-infections/chapter/the-guideline), 3.6.1.d Imaging diagnosis; also 3.7.2.e; [Herness 2020](https://www.aafp.org/pubs/afp/issues/2020/0801/p173.html), Key recommendations for practice |
| Urine dipstick positive is a supportive finding | Supported | [UK Health Security Agency 2026](https://www.gov.uk/government/publications/urinary-tract-infection-diagnosis/diagnosis-of-urinary-tract-infections-quick-reference-tools-for-primary-care), Women under 65, Step 5, dipstick results (outcome: UTI likely) |
| Urine culture positive is the confirmatory finding | Supported | [UK Health Security Agency 2026](https://www.gov.uk/government/publications/urinary-tract-infection-diagnosis/diagnosis-of-urinary-tract-infections-quick-reference-tools-for-primary-care), Men under 65, additional diagnostic points; [European Association of Urology 2026](https://uroweb.org/guidelines/urological-infections/chapter/the-guideline), 3.4.3.b Differential diagnosis |
| CRP high is a screening finding | Supported | [Sandberg 1989](https://doi.org/10.3109/00365548909035682), Abstract (174 women) |
| Care within days is soon enough | Supported | [NHS 2025](https://www.nhs.uk/conditions/kidney-infection/), Urgent advice: ask for an urgent GP appointment or get help from NHS 111 if; [UK Health Security Agency 2026](https://www.gov.uk/government/publications/urinary-tract-infection-diagnosis/diagnosis-of-urinary-tract-infections-quick-reference-tools-for-primary-care), Women under 65, Step 3 |

## Depression

`HD-UNI-18`

| Fact | Check | Read in |
| --- | --- | --- |
| Low mood on most days for two weeks is a core symptom | Supported | [NICE NG222](https://www.nice.org.uk/guidance/ng222/chapter/Recommendations), Terms used in this guideline, Depression (ICD-11 definition); [NHS 2023](https://www.nhs.uk/mental-health/conditions/depression-in-adults/diagnosis/), Opening paragraph |
| Loss of interest in things once enjoyed is a core symptom | Supported | [NICE NG222](https://www.nice.org.uk/guidance/ng222/chapter/Recommendations), Terms used in this guideline, Depression (DSM-5 symptom list); also 1.2.1; [NHS 2023](https://www.nhs.uk/mental-health/conditions/depression-in-adults/symptoms/), Opening paragraph |
| Poor sleep with daytime tiredness is a recognised symptom | Supported | [NICE NG222](https://www.nice.org.uk/guidance/ng222/chapter/Recommendations), Terms used in this guideline, Depression (DSM-5 symptom list); [NHS 2023](https://www.nhs.uk/mental-health/conditions/depression-in-adults/symptoms/), Physical symptoms |
| Finding even small tasks hard to start, and doing less, is a recognised symptom | Supported | [NICE NG222](https://www.nice.org.uk/guidance/ng222/chapter/Recommendations), Terms used in this guideline, Depression (DSM-5 symptom list); [NHS 2023](https://www.nhs.uk/mental-health/conditions/depression-in-adults/symptoms/), Psychological symptoms |
| The listed symptoms are enough for the aliases 'major depressive disorder' and 'severe depressive disorder' | Contradicted. **Kept:** The expected answer is 'depression'. The more specific names are accepted and not required. | [NICE NG222](https://www.nice.org.uk/guidance/ng222/chapter/Recommendations), Terms used in this guideline, Depression (DSM-5 definition) |
| A clinical assessment of mental state and functioning is the central test | Supported | [NICE NG222](https://www.nice.org.uk/guidance/ng222/chapter/Recommendations), 1.2.6 |
| A full blood count is a recognised part of the work-up | Supported | [Lam 2023](https://doi.org/10.1177/07067437241245384), Section 1, assessment, medical workup paragraph |
| MCV is the part of the blood count that matters here | No source found. **Kept:** The test is a full blood count. Haemoglobin, the value the guideline asks for, is reported with it. | [Lam 2023](https://doi.org/10.1177/07067437241245384), Section 1, assessment, medical workup paragraph (full text searched for MCV and macrocytosis: no hit) |
| Clinical assessment plus a blood count is a complete test list | Contradicted. **Open:** TSH can be ordered and is normal in these questions; the answer does not depend on it. The clinical assessment covers earlier mania and does not mention thoughts of self-harm. | [NICE NG145](https://www.nice.org.uk/guidance/ng145/chapter/Recommendations), 1.2.3; [NICE NG222](https://www.nice.org.uk/guidance/ng222/chapter/Recommendations), 1.2.8 (history of mood elevation: 1.2.7) |
| Clinical assessment of depression positive is the confirmatory finding | Supported | [NHS 2023](https://www.nhs.uk/mental-health/conditions/depression-in-adults/diagnosis/), Diagnosis paragraph; [NICE NG222](https://www.nice.org.uk/guidance/ng222/chapter/Recommendations), 1.2.3 |
| TSH normal is a screening finding that excludes thyroid disease | Supported | [NICE NG145](https://www.nice.org.uk/guidance/ng145/chapter/Recommendations), 1.2.3 |
| Haemoglobin normal is a screening finding that excludes anaemia | Supported | [Lam 2023](https://doi.org/10.1177/07067437241245384), Section 1, assessment, medical workup paragraph |
| A routine appointment is soon enough | Supported | [NHS 2023](https://www.nhs.uk/mental-health/conditions/depression-in-adults/diagnosis/), Opening paragraph; [NICE NG222](https://www.nice.org.uk/guidance/ng222/chapter/Recommendations), 1.2.9 |

## Systemic sclerosis (limited cutaneous)

`HD-UNI-02`

| Fact | Check | Read in |
| --- | --- | --- |
| Core symptoms: Raynaud phenomenon, tight finger skin, reflux | Supported | [British Society for Rheumatology 2024](https://doi.org/10.1093/rheumatology/keae394), Digital vasculopathy |
| Deciding result: ACR/EULAR 2013 score of 9 or more (Raynaud 3, sclerodactyly 4 or puffy fingers 2, abnormal nailfold capillaries 2, SSc-specific antibody 3) | Supported | [van den Hoogen 2013](https://doi.org/10.1002/art.38098), Table 1, footnote; [British Society for Rheumatology 2024](https://doi.org/10.1093/rheumatology/keae394), What is the best approach to early diagnosis and classification? (recommendation 1A, 96%) |
| ANA positive, confirmatory | Contradicted. **Corrected:** ANA is now a supporting result. | [Ho 2003](https://doi.org/10.1186/ar628), Anti-nuclear antibodies (ANA); [van den Hoogen 2013](https://doi.org/10.1002/art.38098), Table 2, scleroderma specific antibodies |
| Anti-U1-RNP normal, confirmatory | Supported | [Ho 2003](https://doi.org/10.1186/ar628), Anti-Sm and anti-U1-RNP antibodies |
| Nailfold capillaroscopy positive, supportive | Contradicted. **Corrected:** Nailfold capillaroscopy is now a deciding result. | [British Society for Rheumatology 2024](https://doi.org/10.1093/rheumatology/keae394), Early diagnosis of SSc |
| Oesophageal study positive, supportive | Supported | [Li 2021](https://doi.org/10.1007/s40744-021-00382-0), Traditional Manometric Monitoring and Characteristics |
| ESR high, share 0.25 | Contradicted. **Corrected:** The share is now 0.38. | [Muangchan 2012](https://pubmed.ncbi.nlm.nih.gov/22556030/), Abstract, Results |
| CRP normal | Supported | [Muangchan 2012](https://pubmed.ncbi.nlm.nih.gov/22556030/), Abstract, Conclusion |
| Limited subset: skin change stays distal to the elbows and knees | Supported | [Hudson 2016](https://doi.org/10.1097/MD.0000000000005280), Study measures |
| Diabetic hand disease must be excluded before the finger skin is scored (decisive for q120) | Supported | [van den Hoogen 2013](https://doi.org/10.1002/art.38098), Table 1, item 2a (criteria not applicable); [Cherqaoui 2013](https://doi.org/10.1155/2013/257028), 1. Introduction |

## Axial spondyloarthritis

`HD-UNI-03`

| Fact | Check | Read in |
| --- | --- | --- |
| Core symptoms: back pain starting before 45, night pain, relief with movement, buttock pain, enthesitis, uveitis | Supported | [NICE NG65](https://www.nice.org.uk/guidance/ng65/chapter/Recommendations), Recommendation 1.1.5 |
| The expected answer is 'ankylosing spondylitis' with a negative pelvic X-ray | Contradicted. **Corrected:** The expected answer is now axial spondyloarthritis. | [NICE NG65](https://www.nice.org.uk/guidance/ng65/chapter/Recommendations), Recommendation 1.2.5; [Khan 2019](https://doi.org/10.1002/acr2.11044), Evolution of its classification criteria |
| HLA-B27 positive is the deciding, confirmatory result | Contradicted. **Kept:** The MRI is now a deciding result. HLA-B27 stays one as well, because the ASAS criteria accept it together with two other features. | [Rudwaleit 2009](https://pubmed.ncbi.nlm.nih.gov/19297344/), Abstract, Results; [NICE NG65](https://www.nice.org.uk/guidance/ng65/chapter/Recommendations), Recommendation 1.2.8; [Braun 2023](https://doi.org/10.1136/rmdopen-2023-003102), Abstract |
| Sacroiliac MRI positive, supportive | Contradicted. **Corrected:** MRI of the sacroiliac joints is now a deciding result. | [Rudwaleit 2009](https://pubmed.ncbi.nlm.nih.gov/19297344/), Abstract, Results |
| CRP high, share 1.0 | Contradicted. **Property of the cases:** CRP is raised in every case of this entry because it separates the disease from its registered rival, mechanical back pain; the published shares are cited beside the value. | [NICE NG65](https://www.nice.org.uk/guidance/ng65/chapter/Recommendations), Recommendation 1.2.3; [Burgos-Varga 2016](https://doi.org/10.1186/s13075-016-1027-9), Results, text to Table 4 |
| ESR high, share 0.4 | Supported | [Burgos-Varga 2016](https://doi.org/10.1186/s13075-016-1027-9), Results, text to Table 4 |
| Care is needed the same day or within days | No source found. **Open:** No source gives a time for axial disease. The question set does not ask for the urgency of a diagnosis. | [NICE NG65](https://www.nice.org.uk/guidance/ng65/chapter/Recommendations), Recommendation 1.1.12 |

## Sarcoidosis

`HD-UNI-04`

| Fact | Check | Read in |
| --- | --- | --- |
| Core symptoms: persistent dry cough, breathlessness, erythema nodosum, eye symptoms | Supported | [Sève 2021](https://doi.org/10.3390/cells10040766), Abstract |
| Deciding result: non-necrotising granulomas in tissue, with a compatible picture and other causes excluded | Supported | [American Thoracic Society 2020](https://doi.org/10.1164/rccm.202002-0251ST), Abstract, Background; [Sève 2021](https://doi.org/10.3390/cells10040766), Section on diagnosis, opening paragraph |
| Bronchoscopic biopsy positive, supportive | Contradicted. **Corrected:** The biopsy is now a deciding result. | [Sève 2021](https://doi.org/10.3390/cells10040766), 6. Conclusions |
| Calcium high, confirmatory | Contradicted. **Property of the cases:** Calcium is now a supporting result. It is raised in every case because the entry is sarcoidosis with a high calcium; the published share is cited beside the value. | [American Thoracic Society 2020](https://doi.org/10.1164/rccm.202002-0251ST), Question 6, Summary of evidence |
| PTH low, confirmatory | Contradicted. **Kept:** A low parathyroid hormone separates this high calcium from hyperparathyroidism. The register uses one role for results that confirm and results that exclude. | [American Thoracic Society 2020](https://doi.org/10.1164/rccm.202002-0251ST), Clinical Features Supportive of a Diagnosis of Sarcoidosis (table), footnote |
| IGRA normal, confirmatory | Contradicted. **Kept:** A negative test speaks against tuberculosis. The register uses one role for results that confirm and results that exclude. | [American Thoracic Society 2020](https://doi.org/10.1164/rccm.202002-0251ST), Exclusion of alternative causes |
| 24-hour urinary calcium high, share 0.4 | Supported | [Gwadera Ł 2019](https://doi.org/10.1177/1479973119878713), Epidemiology |
| Calcitriol high, supportive | Supported | [American Thoracic Society 2020](https://doi.org/10.1164/rccm.202002-0251ST), Question 6, Summary of evidence |
| 25-OH vitamin D normal, screening | Supported | [American Thoracic Society 2020](https://doi.org/10.1164/rccm.202002-0251ST), Clinical Features Supportive of a Diagnosis of Sarcoidosis (table), footnote |
| Chest CT positive, supportive | Supported | [Sève 2021](https://doi.org/10.3390/cells10040766), Abstract |
| Serum ACE and soluble IL-2 receptor positive, supportive | Supported | [Konak 2023](https://doi.org/10.36141/svdld.v40i3.14063), Discussion |
| ESR high, share 0.35 | No source found. **Open:** The value stays an estimate. The only series read has 70 patients. | [Konak 2023](https://doi.org/10.36141/svdld.v40i3.14063), Table 2 |
| LDH normal, screening | No source found. **Open:** No published frequency was found. The value is shown as normal. |  |

## New-onset atrial fibrillation

`HD-UNI-08`

| Fact | Check | Read in |
| --- | --- | --- |
| Core symptoms: palpitations, fatigue, dizziness, irregular pulse | Supported | [NICE NG196](https://www.nice.org.uk/guidance/ng196/chapter/Recommendations), Recommendation 1.1.1 |
| Deciding result: ECG with irregular RR intervals and no distinct P waves, confirmatory | Supported | [European Society of Cardiology 2024](https://doi.org/10.1093/eurheartj/ehae176), Section 3.1; [ACC/AHA/ACCP/HRS 2023](https://doi.org/10.1161/CIR.0000000000001193), Table 4, Definitions |
| TSH normal and potassium normal, screening | Supported | [European Society of Cardiology 2024](https://doi.org/10.1093/eurheartj/ehae176), Section 3.4 |
| The name 'new-onset atrial fibrillation' is in use | Supported | [European Society of Cardiology 2024](https://doi.org/10.1093/eurheartj/ehae176), Table 5, First-diagnosed AF |

## Acute kidney injury (dehydration)

`HD-UNI-09`

| Fact | Check | Read in |
| --- | --- | --- |
| Core symptoms and cause: vomiting, poor intake, low urine output (volume depletion) | Supported | [NICE NG148](https://www.nice.org.uk/guidance/ng148/chapter/Recommendations), Recommendation 1.1.10 |
| Deciding result: creatinine up by 26.5 μmol/L or more in 48 hours, or to 1.5 times baseline within 7 days, confirmatory | Supported | [KDIGO 2012](https://doi.org/10.1038/kisup.2012.7), Recommendation 2.1.1; [NICE NG148](https://www.nice.org.uk/guidance/ng148/chapter/Recommendations), Recommendation 1.3.1 |
| Creatinine high, screening | Supported | [NICE NG148](https://www.nice.org.uk/guidance/ng148/chapter/Recommendations), Recommendation 1.3.1 |
| Potassium normal, screening | No source found. **Open:** No published frequency was found. Potassium is shown as normal. | [NICE NG148](https://www.nice.org.uk/guidance/ng148/chapter/Recommendations), Recommendation 1.5.8 |
| Stage 1 is an emergency | No source found. **Open:** No source gives a time for stage 1. The question set does not ask for the urgency of a diagnosis. | [NICE QS76](https://www.nice.org.uk/guidance/qs76/chapter/Quality-statement-3-Response-to-acute-kidney-injury-warning-stage-2-test-result), Quality statement 3 |

## CKD progression

`HD-UNI-10`

| Fact | Check | Read in |
| --- | --- | --- |
| Deciding result: albuminuria or reduced GFR for at least 3 months, confirmatory | Supported | [KDIGO 2024](https://kdigo.org/wp-content/uploads/2024/03/KDIGO-2024-CKD-Guideline.pdf), Nomenclature page and Table 1; [NICE NG203](https://www.nice.org.uk/guidance/ng203/chapter/Recommendations), Recommendation 1.1.13 |
| Progression: eGFR change above 20%, or a doubling of ACR | Supported | [KDIGO 2024](https://kdigo.org/wp-content/uploads/2024/03/KDIGO-2024-CKD-Guideline.pdf), Practice Point 2.1.3; [KDIGO 2024](https://kdigo.org/wp-content/uploads/2024/03/KDIGO-2024-CKD-Guideline.pdf), Practice Point 2.1.5; [NICE NG203](https://www.nice.org.uk/guidance/ng203/chapter/Recommendations), Recommendation 1.3.3 |
| Creatinine high and UACR high, screening | Supported | [KDIGO 2024](https://kdigo.org/wp-content/uploads/2024/03/KDIGO-2024-CKD-Guideline.pdf), Practice Point 1.1.1.1 |
| An NSAID can explain a creatinine rise (present in q287) | Supported | [NICE NG203](https://www.nice.org.uk/guidance/ng203/chapter/Recommendations), Recommendation 1.3.8 |

## Acute calculous cholecystitis

`HD-UNI-11`

| Fact | Check | Read in |
| --- | --- | --- |
| Core symptoms: right upper quadrant pain, fever, nausea | Supported | [World Society of Emergency Surgery 2020](https://doi.org/10.1186/s13017-020-00336-x), Section 1, statement 1.2 |
| Deciding result: ultrasound together with local and systemic signs, confirmatory | Supported | [Yokoe 2012](https://doi.org/10.1007/s00534-012-0548-0), TG13 diagnostic criteria for acute cholecystitis (table), adopted unchanged in 2018; [Yokoe 2018](https://doi.org/10.1002/jhbp.515), Abstract; [World Society of Emergency Surgery 2020](https://doi.org/10.1186/s13017-020-00336-x), Section 1, statement 1.2 |
| One label for two diseases: 'cholelithiasis or acute cholecystitis' | Contradicted. **Corrected:** The expected answer is now acute cholecystitis. Gallstones alone are not accepted. | [Yokoe 2012](https://doi.org/10.1007/s00534-012-0548-0), Revision of TG07 diagnostic criteria; [NICE CG188](https://www.nice.org.uk/guidance/cg188/chapter/1-Recommendations), Recommendation 1.2.4 |
| CRP high as the systemic sign (16.92 and 13.03 mg/L) | Contradicted. **Corrected:** CRP is now 50 mg/L or more in new cases and in the stored ones. | [Hirota 2007](https://doi.org/10.1007/s00534-006-1159-4), Discussion of the criteria (Table 1) |
| WBC high, supportive | Supported | [Gruber 1996](https://pubmed.ncbi.nlm.nih.gov/8780469/), Abstract, Results |
| ALP high and GGT high, supportive | Contradicted. **Corrected:** Both rows were removed. The values follow the patient's background and are normal on both pages. | [World Society of Emergency Surgery 2020](https://doi.org/10.1186/s13017-020-00336-x), Section 2, discussion of statement 2.1; [World Society of Emergency Surgery 2020](https://doi.org/10.1186/s13017-020-00336-x), Section 2, opening paragraph on liver function tests (diagnosis of bile duct stones) |
| Total bilirubin normal, supportive | Supported | [World Society of Emergency Surgery 2020](https://doi.org/10.1186/s13017-020-00336-x), Section 2, discussion of statement 2.1 |

## Acute pancreatitis

`HD-UNI-12`

| Fact | Check | Read in |
| --- | --- | --- |
| Core symptoms: sudden constant upper abdominal pain through to the back, vomiting | Supported | [NICE NG104](https://www.nice.org.uk/guidance/ng104/chapter/Recommendations), Section 1.2, introduction |
| Deciding result: two of three (typical pain, lipase above 3 times the upper limit, imaging); lipase is confirmatory | Supported | [American College of Gastroenterology 2024](https://doi.org/10.14309/ajg.0000000000002645), Diagnosis, Summary of evidence; [World Society of Emergency Surgery 2019](https://doi.org/10.1186/s13017-019-0247-0), Statements (severity grading), Discussion |
| Pancreatic imaging positive, confirmatory | Supported | [American College of Gastroenterology 2024](https://doi.org/10.14309/ajg.0000000000002645), Diagnosis, key concept 1 |
| CRP high, supportive | No source found. **Kept:** CRP stays a supporting result. The sources use it for severity. | [World Society of Emergency Surgery 2019](https://doi.org/10.1186/s13017-019-0247-0), Statements (diagnostic laboratory parameters) |
| Triglycerides high, supportive | Contradicted. **Corrected:** The row was removed. The value follows the patient's background. | [American College of Gastroenterology 2024](https://doi.org/10.14309/ajg.0000000000002645), Etiology; [World Society of Emergency Surgery 2019](https://doi.org/10.1186/s13017-019-0247-0), Statements (diagnostic laboratory parameters) |

## Metabolic dysfunction-associated advanced liver fibrosis

`HD-UNI-13`

| Fact | Check | Read in |
| --- | --- | --- |
| Tiredness, dull discomfort under the right ribs and poor appetite fit, but cannot decide | Supported | [Rinella 2023](https://doi.org/10.1097/HEP.0000000000000323), How should NAFLD be managed in primary care and endocrinology practice settings? |
| Fibrosis assessment positive is confirmatory: VCTE at least 12 kPa or MRE at least 3.63 kPa | Supported | [EASL 2024](https://doi.org/10.1159/000539371), Table 6, VCTE liver stiffness, rule-in cut-off; [Rinella 2023](https://doi.org/10.1097/HEP.0000000000000323), Elastography; [Rinella 2023](https://doi.org/10.1097/HEP.0000000000000323), Table 5, MRE |
| The metabolic cause can be named without showing liver fat or excluding other causes | Contradicted. **Corrected:** The elastography report now states the liver fat, and the record states no alcohol and negative hepatitis B and C tests. | [EASL 2024](https://doi.org/10.1159/000539371), Preamble; [Rinella 2023](https://doi.org/10.1097/HEP.0000000000000323), Initial evaluation of a patient with NAFLD; [van der Poorten 2013](https://pubmed.ncbi.nlm.nih.gov/22996622/), Abstract |
| ALT high is a screening sign | Supported | [EASL 2024](https://doi.org/10.1159/000539371), Summary |
| AST high is a screening sign | Supported | [Rinella 2023](https://doi.org/10.1097/HEP.0000000000000323), How should NAFLD be managed in primary care and endocrinology practice settings? |
| ALT and AST are raised in every case | Contradicted. **Corrected:** ALT is now raised in 78% of cases. No figure was found for AST, which stays raised in every case. | [Rinella 2023](https://doi.org/10.1097/HEP.0000000000000323), Pearls for the assessment of NAFLD; [Ma 2020](https://pubmed.ncbi.nlm.nih.gov/31937252/), Abstract, conclusions |
| FIB-4 comes first, then elastography | Supported | [EASL 2024](https://doi.org/10.1159/000539371), Recommended strategy in adults with suspected MASLD |
| A FIB-4 above 1.3 is abnormal at any age (upper limit shown on every page) | Contradicted. **Corrected:** The limit is now 2.0 from the age of 65. | [EASL 2024](https://doi.org/10.1159/000539371), Screening, case-finding, diagnosis and monitoring; text on FIB-4 |

## Iron deficiency anaemia (chronic gastrointestinal blood loss)

`HD-UNI-14`

| Fact | Check | Read in |
| --- | --- | --- |
| Tiredness, palpitations and pale skin are core symptoms | Supported | [NHS 2024](https://www.nhs.uk/conditions/iron-deficiency-anaemia/), Symptoms of iron deficiency anaemia |
| Black stools without iron tablets point to bleeding in the gut | Supported | [Siau 2020](https://doi.org/10.1136/flgastro-2019-101395), Rationale for the first statement (trigger for the bundle) |
| Haemoglobin low: below 130 g/L in men | Supported | [Snook 2021](https://doi.org/10.1136/gutjnl-2021-325210), Definitions, Anaemia |
| Ferritin low is confirmatory; q135 has 20.27 ng/mL | Supported | [Snook 2021](https://doi.org/10.1136/gutjnl-2021-325210), Definitions, Iron deficiency; [Sonoda 2021](https://doi.org/10.1053/j.gastro.2020.06.046), Key Points for Practice |
| TSAT low is confirmatory | Supported | [Iolascon 2024](https://doi.org/10.1002/hem3.108), Diagnosis |
| MCV low is only supportive | Supported | [Snook 2021](https://doi.org/10.1136/gutjnl-2021-325210), Definitions, Iron deficiency |
| Gastroscopy plus colonoscopy is the source work-up and a positive result is supportive | Supported | [Snook 2021](https://doi.org/10.1136/gutjnl-2021-325210), Initial clinical assessment, statement 11 |
| Coeliac serology and urinalysis belong to the work-up | Supported | [Snook 2021](https://doi.org/10.1136/gutjnl-2021-325210), Initial clinical assessment, statement 7 |
| It is an emergency when black stools are present | Supported | [Siau 2020](https://doi.org/10.1136/flgastro-2019-101395), Consensus statements, first statement |

## Community-acquired pneumonia

`HD-UNI-16`

| Fact | Check | Read in |
| --- | --- | --- |
| Cough, fever, sputum, breathlessness and pain on breathing in are core symptoms | Supported | [Womack 2022](https://www.aafp.org/pubs/afp/issues/2022/0600/p625.html), Diagnosis, Signs and symptoms; [NHS 2026](https://www.nhs.uk/conditions/pneumonia/), Urgent advice |
| A new focal opacity on chest X-ray is confirmatory | Supported | [Metlay 2019](https://doi.org/10.1164/rccm.201908-1581ST), Overview; [Woodhead 2011](https://doi.org/10.1111/j.1469-0691.2011.03672.x), Definitions, Definite community-acquired pneumonia |
| The CT may read 'no significant abnormality' while an infiltrate is reported | Contradicted. **Corrected:** A scan of the region now reports the finding the case has. | [Claessens 2015](https://pubmed.ncbi.nlm.nih.gov/26168322/), Abstract, results; [Womack 2022](https://www.aafp.org/pubs/afp/issues/2022/0600/p625.html), Diagnosis, Diagnostic testing |
| CRP high is a screening sign | Supported | [Polverino 2026](https://doi.org/10.1183/13993003.01601-2024), Biomarkers, Summary statements |
| A CRP just above the laboratory limit (13.37 mg/L in q278) counts as high for pneumonia | Contradicted. **Corrected:** CRP is now 50 mg/L or more in new cases and in the stored ones. | [Woodhead 2011](https://doi.org/10.1111/j.1469-0691.2011.03672.x), How to differentiate between pneumonia and other respiratory tract infections, recommendation; [Ebell 2020](https://pubmed.ncbi.nlm.nih.gov/32100377/), Abstract, results; [van Vugt 2013](https://pubmed.ncbi.nlm.nih.gov/23633005/), Abstract, results |
| WBC high is supportive | Supported | [Ebell 2020](https://pubmed.ncbi.nlm.nih.gov/32100377/), Abstract, results |
| Care is needed the same day | Supported | [NHS 2026](https://www.nhs.uk/conditions/pneumonia/), Urgent advice |

## Undiagnosed COPD

`HD-UNI-17`

| Fact | Check | Read in |
| --- | --- | --- |
| Months of cough with phlegm, worsening breathlessness on exertion and chest noise are core symptoms | Supported | [Global Initiative for Chronic Obstructive Lung Disease 2027](https://goldcopd.org/wp-content/uploads/2026/11/GOLD-Report-2027-FINAL-v1.1-20Nov2026_WMV.pdf), Chapter 1, Clinical presentation, p. 7 |
| Obstruction after a bronchodilator positive is confirmatory: FEV1/FVC below 0.7 after a bronchodilator | Supported | [Global Initiative for Chronic Obstructive Lung Disease 2027](https://goldcopd.org/wp-content/uploads/2026/11/GOLD-Report-2027-FINAL-v1.1-20Nov2026_WMV.pdf), Chapter 2, Diagnosis, p. 23; [Lung Foundation Australia 2025](https://copdx.org.au/copd-x-plan/confirm-diagnosis/), Chapter C, introduction (diagnosis is usually based on) |
| The ratio alone separates COPD from asthma | Contradicted. **Open:** The report gives the ratio after the bronchodilator, which is the criterion of the guideline. It does not give FEV1 or the change. | [Global Initiative for Chronic Obstructive Lung Disease 2027](https://goldcopd.org/wp-content/uploads/2026/11/GOLD-Report-2027-FINAL-v1.1-20Nov2026_WMV.pdf), Comorbidities, Asthma, p. 135; [Lung Foundation Australia 2025](https://copdx.org.au/copd-x-plan/confirm-diagnosis/c4-assessing-acute-response-to-bronchodilators/c41-confirm-or-exclude-asthma/), C4.1 Confirm or exclude asthma |
| The entry has no lower age limit (q103 is 30-34) | Contradicted. **Corrected:** The entry now starts at 35 years, and the one younger patient was moved to that age. | [GPnotebook NG115](https://gpnotebook.com/pages/respiratory-and-chest-medicine/distinguishing-asthma-and-copd), Table, columns COPD and Asthma; [Global Initiative for Chronic Obstructive Lung Disease 2027](https://goldcopd.org/wp-content/uploads/2026/11/GOLD-Report-2027-FINAL-v1.1-20Nov2026_WMV.pdf), Chapter 1, COPD in young individuals, p. 13 |
| Spirometry and chest X-ray complete the work-up | Contradicted. **Open:** Testing for alpha-1 antitrypsin deficiency follows the diagnosis. It is not among the tests that can be ordered. | [Global Initiative for Chronic Obstructive Lung Disease 2027](https://goldcopd.org/wp-content/uploads/2026/11/GOLD-Report-2027-FINAL-v1.1-20Nov2026_WMV.pdf), Chapter 2, Alpha-1 antitrypsin deficiency, p. 54 |
| Chest X-ray is there to exclude other causes | Supported | [Global Initiative for Chronic Obstructive Lung Disease 2027](https://goldcopd.org/wp-content/uploads/2026/11/GOLD-Report-2027-FINAL-v1.1-20Nov2026_WMV.pdf), Chapter 2, Imaging, p. 51 |

## Statin-associated muscle symptoms

`HD-UNI-19`

| Fact | Check | Read in |
| --- | --- | --- |
| Symmetrical pain of thighs and shoulders with trouble rising is the typical pattern | Supported | [Stroes 2015](https://doi.org/10.1093/eurheartj/ehv043), Assessment and diagnosis of statin-associated muscle symptoms |
| It starts within weeks of beginning the statin or raising the dose (q242: 7 days after 80 mg) | Supported | [Stroes 2015](https://doi.org/10.1093/eurheartj/ehv043), Assessment and diagnosis of statin-associated muscle symptoms |
| The registered findings contain what confirms the diagnosis | Contradicted. **Property of the cases:** The expected answer rests on the timing of the drug and the symptoms. The entry now says that no laboratory test confirms it. | [Stroes 2015](https://doi.org/10.1093/eurheartj/ehv043), Conclusions; [Cheeley 2022](https://pubmed.ncbi.nlm.nih.gov/35718660/), Abstract; [Cholesterol Treatment Trialists' Collaboration 2022](https://pubmed.ncbi.nlm.nih.gov/36049498/), Abstract, findings (year 1) |
| TSH normal is confirmatory (and the only key result of q242) | Contradicted. **Kept:** A normal TSH excludes hypothyroid muscle disease. Creatine kinase was added as the second key result. | [Stroes 2015](https://doi.org/10.1093/eurheartj/ehv043), Management of statin-associated muscle symptoms; [Rosenson 2017](https://doi.org/10.1007/s10557-017-6723-4), Feedback on potential clinical use of the SAMS-CI |
| CK high is only supportive | Supported | [Stroes 2015](https://doi.org/10.1093/eurheartj/ehv043), Abstract |
| Creatinine normal is a screening check against muscle breakdown | Supported | [Stroes 2015](https://doi.org/10.1093/eurheartj/ehv043), Patients with muscle symptoms and elevated serum creatine kinase levels (>4x upper limit of normal) |

## Gastroparesis (delayed gastric emptying)

`HD-UNI-20`

| Fact | Check | Read in |
| --- | --- | --- |
| Fullness after little food, nausea after meals and late vomiting are core symptoms | Supported | [Camilleri 2022](https://doi.org/10.14309/ajg.0000000000001874), Introduction |
| Gastric retention positive on solid-meal scintigraphy is confirmatory (more than 10% left at 4 hours) | Supported | [Camilleri 2022](https://doi.org/10.14309/ajg.0000000000001874), Recommendation 2; [Camilleri 2022](https://doi.org/10.14309/ajg.0000000000001874), Potential confounding between gastroparesis and functional dyspepsia; [Staller 2025](https://pubmed.ncbi.nlm.nih.gov/40976635/), Abstract, background |
| Three hours of imaging are enough (name of the test: 'at least 3 hours, preferably 4 hours') | Contradicted. **Corrected:** The test now runs for 4 hours. | [Staller 2025](https://pubmed.ncbi.nlm.nih.gov/40976635/), Abstract, conclusions |
| Gastric obstruction negative is confirmatory (required by definition) | Supported | [Camilleri 2022](https://doi.org/10.14309/ajg.0000000000001874), Introduction |
| Glucose belongs to the work-up | Supported | [Camilleri 2022](https://doi.org/10.14309/ajg.0000000000001874), Optimal glucose control reduces the future risk of aggravation of the gastroparesis |

## Early type 2 diabetes/insulin resistance

`JD-IR`

| Fact | Check | Read in |
| --- | --- | --- |
| Thirst, night-time urination, tiredness and blurred vision are core symptoms | Supported | [NIDDK 2024](https://www.niddk.nih.gov/health-information/diabetes/overview/symptoms-causes), What are the symptoms of diabetes? |
| Dark, thick, velvety neck skin (acanthosis nigricans) goes with it | Supported | [NHS 2024](https://www.nhs.uk/conditions/acanthosis-nigricans/), Symptoms; Causes |
| Type 2 diabetes is diagnosed by HbA1c of 6.5% or fasting glucose of 7.0 mmol/L, with two abnormal results | Supported | [Sacks 2023](https://doi.org/10.1093/clinchem/hvad080), Table 4, note; [EASL 2024](https://doi.org/10.1159/000539371), Table 3, dysglycaemia or type 2 diabetes |
| HbA1c high and Fasting glucose high are only screening signs | Contradicted. **Kept:** In the register, 'screening' means that a value is measured at the first visit and shown there. Both remain the diagnostic tests. | [Sacks 2023](https://doi.org/10.1093/clinchem/hvad080), Hb A1c, Screening/diagnosis, recommendation (grade A); [American Diabetes Association 2026](https://diabetes.org/about-diabetes/diagnosis), What is the A1C test and what does it show? |
| Insulin high is confirmatory (and the only key result of q160) | Contradicted. **Kept:** The entry is insulin resistance with early type 2 diabetes, and insulin separates it from autoimmune diabetes. The score of the answer does not depend on ordering it. | [Sacks 2023](https://doi.org/10.1093/clinchem/hvad080), Insulin and precursors, Diagnosis, recommendation (grade B); [NIDDK 2025](https://www.niddk.nih.gov/health-information/diabetes/overview/what-is-diabetes/prediabetes-insulin-resistance), How do health care professionals diagnose insulin resistance and prediabetes?; [Kaur 2021](https://pubmed.ncbi.nlm.nih.gov/34602788/), Abstract, results |
| C-peptide high is supportive | Supported | [Sacks 2023](https://doi.org/10.1093/clinchem/hvad080), Insulin and precursors, Diagnosis, recommendation (grade B) |
| HbA1c high, share 1.0 | Supported | [NCD Risk Factor Collaboration 2015](https://pubmed.ncbi.nlm.nih.gov/26109024/), Abstract, findings |
| Fasting glucose high, share 0.35 | Contradicted. **Corrected:** The share is now 0.78. | [Carson 2010](https://pubmed.ncbi.nlm.nih.gov/19808920/), Abstract, results |
| Triglycerides high, share 0.45 | Supported | [Fan 2019](https://pubmed.ncbi.nlm.nih.gov/31575639/), Abstract, results |
| C-peptide high, share 0.5 | No source found. **Open:** No published share was found. C-peptide now moves together with insulin. |  |

## Obstructive sleep apnoea (OSA)

`JD-OSA`

| Fact | Check | Read in |
| --- | --- | --- |
| Daytime sleepiness, headache on waking and snoring are core symptoms | Supported | [Semelka 2016](https://www.aafp.org/pubs/afp/issues/2016/0901/p355.html), Diagnosis, Clinical history |
| Night-time urination is a symptom | Supported | [Semelka 2016](https://www.aafp.org/pubs/afp/issues/2016/0901/p355.html), Diagnosis |
| Blood pressure that stays high despite several drugs points to OSA | Supported | [Pedrosa 2011](https://pubmed.ncbi.nlm.nih.gov/21968750/), Abstract, results |
| AHI high on polysomnography is confirmatory: 5 or more per hour with symptoms, 15 or more without | Supported | [Kapur 2017](https://pubmed.ncbi.nlm.nih.gov/28162150/), Abstract, good practice statements; [Semelka 2016](https://www.aafp.org/pubs/afp/issues/2016/0901/p355.html), Diagnosis, Polysomnography |
| Severity: 5-14 mild, 15-29 moderate, 30 or more severe | Supported | [Gawrys 2024](https://www.aafp.org/pubs/afp/issues/2024/0700/obstructive-sleep-apnea.html), Introduction |
| Haemoglobin high (screening), share 0.08 | Contradicted. **Corrected:** The share is now 0.02. | [Martelli 2022](https://pubmed.ncbi.nlm.nih.gov/35962574/), Abstract, results; [Nguyen 2017](https://pubmed.ncbi.nlm.nih.gov/29206630/), Abstract, results |

## Primary hypothyroidism (Hashimoto thyroiditis)

`JD-HYPO`

| Fact | Check | Read in |
| --- | --- | --- |
| Raised TSH with low free T4 decides primary hypothyroidism (confirmatory) | Supported | [Roberts 2004](https://doi.org/10.1016/s0140-6736(04)15696-1), abstract; [American Association of Clinical Endocrinologists and American Thyroid Association 2012](https://doi.org/10.4158/ep12280.gl), abstract, conclusions |
| TPO antibody positive (confirmatory) marks the autoimmune, Hashimoto cause | Supported | [Froehlich 2017](https://doi.org/10.3389/fimmu.2017.00521), section Thyroid Peroxidase |
| LDL cholesterol high, share 0.45 (screening) | Supported | [Al-Odat 2024](https://doi.org/10.3892/br.2024.1826), abstract, results |
| Core symptoms: fatigue, cold intolerance, weight gain, hoarse voice | Supported | [Chaker 2017](https://doi.org/10.1016/s0140-6736(17)30703-1), abstract |
| Untreated overt hypothyroidism raises HbA1c without diabetes (bears on HbA1c 6.5% in q268) | Supported | [Kim 2010](https://doi.org/10.2337/dc10-0988), abstract, conclusions; [National Institute of Diabetes and Digestive and Kidney Diseases 2018](https://www.niddk.nih.gov/health-information/diagnostic-tests/a1c-test), A1C results and what the numbers mean |

## Latent autoimmune diabetes in adults (LADA)

`JD-LADA`

| Fact | Check | Read in |
| --- | --- | --- |
| GAD antibody positive is the deciding test (confirmatory) | Supported | [Buzzetti 2020](https://doi.org/10.2337/dbi20-0017), Identifying Subjects With LADA, ii) Autoantibodies; [Zhou 2013](https://doi.org/10.2337/db12-0207), abstract |
| LADA = adult onset, islet antibody, no insulin for at least 6 months | Supported | [Buzzetti 2020](https://doi.org/10.2337/dbi20-0017), Identifying Subjects With LADA; [ADA and EASD 2026](https://doi.org/10.1007/s00125-026-06833-z), Section 2, Differentiating type 1 diabetes from type 2 diabetes |
| Fasting insulin low is a diagnostic or discriminating test (confirmatory, key result in all nine questions) | Contradicted. **Corrected:** Insulin is now a supporting result, the GAD antibody is the deciding one, and C-peptide moves together with insulin. | [Leighton 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5446389/), What is C-Peptide and Why Might it be Useful in Clinical Practice?; [Buzzetti 2020](https://doi.org/10.2337/dbi20-0017), abstract |
| C-peptide low (supportive, share 0.5) | Supported | [ADA and EASD 2026](https://doi.org/10.1007/s00125-026-06833-z), Section 2, C-peptide measurement; [Buzzetti 2020](https://doi.org/10.2337/dbi20-0017), Diagnostic Challenges in LADA, C-peptide >0.7 nmol/L; [Buzzetti 2020](https://doi.org/10.2337/dbi20-0017), Diagnostic Challenges in LADA, C-peptide &lt;0.3 nmol/L; [Aleman-Contreras 2024](https://doi.org/10.3390/life14050550), abstract, results |
| HbA1c and fasting glucose high, share 1.0 (screening) | Supported | [National Institute of Diabetes and Digestive and Kidney Diseases 2018](https://www.niddk.nih.gov/health-information/diagnostic-tests/a1c-test), A1C results and what the numbers mean |
| Ketone-positive urine shown in all nine questions | No source found. **Open:** Ketones are an occasional sign of insulin deficiency in this entry. The deciding result is the GAD antibody. | [ADA and EASD 2026](https://doi.org/10.1007/s00125-026-06833-z), Section 2, table notes; [Zhou 2013](https://doi.org/10.2337/db12-0207), abstract |

## Vitamin B12 deficiency

`JD-B12`

| Fact | Check | Read in |
| --- | --- | --- |
| Serum B12 low decides (confirmatory); all six questions show 71-95 ng/L | Supported | [Association for Laboratory Medicine NG239](https://labmed.org.uk/asset/C2438561-FB65-40BB-82B56E67491BB1E6), Summary of Guidance, threshold table (total B12, ng/L); [British Committee for Standards in Haematology 2014](https://doi.org/10.1111/bjh.12959), abstract |
| Methylmalonic acid high, share 0.98 (confirmatory) | Supported | [Savage 1994](https://pubmed.ncbi.nlm.nih.gov/8154512/), abstract, results |
| Homocysteine high, share 1.0 (confirmatory, key result in all six questions) | Contradicted. **Corrected:** Homocysteine is now a supporting result with the published share. Methylmalonic acid decides. | [British Committee for Standards in Haematology 2014](https://doi.org/10.1111/bjh.12959), abstract; [Savage 1994](https://pubmed.ncbi.nlm.nih.gov/8154512/), abstract, results; [Wolffenbuttel 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6543499/), Biochemistry and Diagnosis |
| The condition is labelled 'vitamin B12 deficiency (subacute combined degeneration)' | Contradicted. **Corrected:** The expected answer is now vitamin B12 deficiency. | [Briani 2013](https://pmc.ncbi.nlm.nih.gov/articles/PMC3847746/), 3.3 Neurological Manifestation of Cobalamin Deficiency; [Briani 2013](https://pmc.ncbi.nlm.nih.gov/articles/PMC3847746/), 3.3 Neurological Manifestation of Cobalamin Deficiency |
| Haemoglobin low, share 0.7 (screening) | Supported | [Savage 1994](https://pubmed.ncbi.nlm.nih.gov/8154512/), abstract, results |
| Mean corpuscular volume high (supportive) | Supported | [Savage 1994](https://pubmed.ncbi.nlm.nih.gov/8154512/), abstract, results |
| Intrinsic factor antibody positive (supportive) | Supported | [Sedlakova 2010](https://pubmed.ncbi.nlm.nih.gov/20925249/), abstract, results |
| Core symptoms: numb hands and feet, unsteady gait, poor memory, sore smooth tongue | Supported | [Lindenbaum 1988](https://pubmed.ncbi.nlm.nih.gov/3374544/), abstract |

## Cushing syndrome

`JD-CUSH`

| Fact | Check | Read in |
| --- | --- | --- |
| Dexamethasone suppression, 24-hour urinary free cortisol and late-night salivary cortisol decide (confirmatory) | Supported | [Endocrine Society 2008](https://doi.org/10.1210/jc.2008-0125), recommendation 3.4; [Pituitary Society 2026](https://doi.org/10.1210/clinem/dgag279), Box 1, page 3; [Sureshkumar and colleagues 2025](https://www.ccjm.org/content/ccjom/93/9/515.full.pdf), Mild autonomous cortisol secretion |
| Urinary free cortisol and midnight salivary cortisol high, share 1.0 each | Contradicted. **Property of the cases:** Both are raised in every case because the expected answer rests on them; the pooled sensitivities are cited beside the values. | [Galm 2020](https://doi.org/10.1210/clinem/dgaa105), abstract, data synthesis |
| Morning (8 am) serum cortisol high is diagnostic (confirmatory) | Contradicted. **Corrected:** Morning cortisol is now a supporting result. | [Endocrine Society 2008](https://doi.org/10.1210/jc.2008-0125), recommendation 3.5 |
| ACTH high is diagnostic (confirmatory) | Contradicted. **Corrected:** ACTH is now a supporting result. | [Endocrine Society 2008](https://doi.org/10.1210/jc.2008-0125), recommendation 3.5; [Pituitary Society 2026](https://doi.org/10.1210/clinem/dgag279), Box 1, page 3; [American Family Physician 2024](https://www.aafp.org/pubs/afp/issues/2024/0900/cushings-syndrome.html), introduction |
| Pituitary and adrenal imaging positive helps the diagnosis (supportive) | Contradicted. **Kept:** Imaging is a supporting result. No expected answer rests on it. | [Endocrine Society 2008](https://doi.org/10.1210/jc.2008-0125), recommendation 3.5; [Biagetti 2026](https://doi.org/10.1210/clinem/dgag187), Results, patient characteristics |
| Fasting glucose high, share 0.5 (screening) | Supported | [Almalki 2026](https://doi.org/10.3389/fendo.2026.1948006), Results, Comorbidities |
| Potassium low, share 0.18 (screening) | Supported | [Almalki 2026](https://doi.org/10.3389/fendo.2026.1948006), Results, Comorbidities |
| Core symptoms: central fat, purple striae, bruising, limb weakness | Supported | [Mazziotti 2011](https://doi.org/10.1016/j.tem.2011.09.001), abstract |

## Primary aldosteronism

`JD-ALDO`

| Fact | Check | Read in |
| --- | --- | --- |
| Aldosterone high with renin low, read as a ratio, decides (confirmatory) | Supported | [Endocrine Society 2025](https://doi.org/10.1210/clinem/dgaf284), recommendation 3, technical remarks; [Endocrine Society 2025](https://doi.org/10.1210/clinem/dgaf284), recommendation 3, technical remarks; [Japan Endocrine Society 2021](https://doi.org/10.1507/endocrj.EJ21-0508), abstract |
| Salt-loading (aldosterone suppression) test positive (supportive) | Supported | [Endocrine Society 2025](https://doi.org/10.1210/clinem/dgaf284), abstract, results |
| Adrenal imaging positive (supportive) | Supported | [Endocrine Society 2025](https://doi.org/10.1210/clinem/dgaf284), question 6, background |
| Potassium low, share 0.3 (screening) | Supported | [Endocrine Society 2025](https://doi.org/10.1210/clinem/dgaf284), question 3, background |
| Sodium high, share 0.12 (screening) | Supported | [Gregoire 1994](https://doi.org/10.1016/s0025-6196(12)61380-9), abstract, results |
| Core symptoms: resistant hypertension, limb weakness, waking to pass urine | Supported | [Yang 2026](https://doi.org/10.3389/fendo.2026.1910992), 2.2 Clinical manifestations and diagnostic process of PA |
| Primary aldosteronism and ACTH-dependent Cushing syndrome can coexist (q150) | Supported | [Friedman 2026](https://doi.org/10.1210/jcemcr/luag114), abstract; [Gao 2023](https://doi.org/10.1186/s12902-023-01454-8), Discussion and conclusions |

## Hyperthyroidism (Graves disease)

`JD-GRAVES`

| Fact | Check | Read in |
| --- | --- | --- |
| TSH low, FT4 high and TSH-receptor antibody positive decide (confirmatory) | Supported | [European Thyroid Association 2018](https://doi.org/10.1159/000490384), abstract; [Tozzoli 2012](https://doi.org/10.1016/j.autrev.2012.07.003), abstract, results |
| Thyroid uptake and ultrasound positive (supportive) | Supported | [Hennessey 1996](https://pubmed.ncbi.nlm.nih.gov/8816575/), abstract |
| TPO antibody positive, share 0.72 (supportive) | Supported | [Froehlich 2017](https://doi.org/10.3389/fimmu.2017.00521), section Thyroid Peroxidase |
| Triglycerides low, share 0.2 (screening) | Contradicted. **Corrected:** The row was removed. The value follows the patient's background. | [Rizos 2011](https://pmc.ncbi.nlm.nih.gov/articles/PMC3109527/), 4. Overt and subclinical hyperthyroidism; [Rizos 2011](https://pmc.ncbi.nlm.nih.gov/articles/PMC3109527/), 4. Overt and subclinical hyperthyroidism |
| Core symptoms: weight loss, palpitations, tremor, heat intolerance, sweating, irritability | Supported | [Froehlich 2017](https://doi.org/10.3389/fimmu.2017.00521), section Graves' Disease |

## Polycystic ovary syndrome (PCOS)

`JD-PCOS`

| Fact | Check | Read in |
| --- | --- | --- |
| Diagnosis needs two of three criteria and exclusion of other causes | Supported | [Teede 2023](https://doi.org/10.1093/humrep/dead156), Discussion; [Endocrine Society 2013](https://pmc.ncbi.nlm.nih.gov/articles/PMC5399492/), recommendation 1.1 |
| Prolactin and 17-hydroxyprogesterone normal are the exclusion tests (confirmatory) | Supported | [Endocrine Society 2013](https://pmc.ncbi.nlm.nih.gov/articles/PMC5399492/), 1.1 Evidence and Table 3; [Muderris 2011](https://doi.org/10.4103/0256-4947.77500), abstract, conclusion |
| Testosterone high (confirmatory) | Supported | [Teede 2023](https://doi.org/10.1093/humrep/dead156), recommendation 1.2.1 |
| SHBG low is a diagnostic test (confirmatory, key result) | Contradicted. **Corrected:** Sex hormone-binding globulin is now a supporting result. | [Teede 2023](https://doi.org/10.1093/humrep/dead156), recommendation 1.2.1; [Muderris 2011](https://doi.org/10.4103/0256-4947.77500), Discussion |
| AMH high (supportive) | Supported | [Teede 2023](https://doi.org/10.1093/humrep/dead156), recommendation 1.5.1 |
| Fasting insulin high, share 0.55 (screening, routine at the first visit) | Contradicted. **Corrected:** Fasting insulin is no longer shown at the first visit. It can be ordered. | [Teede 2023](https://doi.org/10.1093/humrep/dead156), practice point 1.9.12; [DeUgarte 2005](https://doi.org/10.1016/j.fertnstert.2004.11.070), abstract, conclusions |
| C-peptide high, share 0.5 (supportive) | No source found. **Open:** No published share was found. C-peptide now moves together with insulin. |  |
| Hirsutism as core symptom | Supported | [Teede 2023](https://doi.org/10.1093/humrep/dead156), recommendation 1.3.1 |
| The syndrome was renamed polyendocrine metabolic ovarian syndrome (PMOS) in 2026 | Supported | [Teede 2026](https://doi.org/10.1016/s0140-6736(26)00717-8), abstract |

## Questions where the suspected condition is absent

Some questions show a negative result of the deciding test. The expected answer is then that the suspected condition is not confirmed.

### New-onset atrial fibrillation excluded

| Fact | Check | Read in |
| --- | --- | --- |
| Atrial fibrillation is diagnosed only when an ECG shows it. | Supported | [Van Gelder 2024](https://doi.org/10.1093/eurheartj/ehae176), Section 3.2, Recommendation Table 1 (Class I, Level A), p. 3328; [NICE NG196](https://docs.bvsalud.org/biblioref/2022/02/1357586/atrial-fibrillation-diagnosis-and-management-pdf-66142085507269.pdf), Recommendation 1.1.2 [2021] |
| A 12-lead ECG recorded during palpitations decides whether that episode is an arrhythmia; sinus rhythm means that episode was not atrial fibrillation. | Supported | [Raviele 2011](https://academic.oup.com/europace/article/13/7/920/447305), Section "Standard electrocardiogram - During palpitations"; [Ribero-Vargas 2025](https://doi.org/10.7759/cureus.97748), Section "Review", paragraph on the 12-lead ECG |
| Limit: one normal ECG does not exclude paroxysmal atrial fibrillation. | Supported | [NICE NG196](https://docs.bvsalud.org/biblioref/2022/02/1357586/atrial-fibrillation-diagnosis-and-management-pdf-66142085507269.pdf), Recommendation 1.1.3 [2021]; [Palpitations 2017](https://www.aafp.org/pubs/afp/issues/2017/1215/p784.html), Section "Diagnostic Testing" |
| After the negative ECG it is enough to 'reassess if they recur' (wording of the expected answer in q083 and q019). | Contradicted. **Corrected:** The expected answer now asks to record the rhythm again if the palpitations recur. | [NICE NG196](https://docs.bvsalud.org/biblioref/2022/02/1357586/atrial-fibrillation-diagnosis-and-management-pdf-66142085507269.pdf), Recommendation 1.1.3 [2021], second bullet; [Palpitations 2017](https://www.aafp.org/pubs/afp/issues/2017/1215/p784.html), Section "Diagnostic Testing" |

### Undiagnosed COPD excluded

| Fact | Check | Read in |
| --- | --- | --- |
| COPD needs a post-bronchodilator FEV1/FVC below 0.7. | Supported | [GOLD 2027](https://goldcopd.org/wp-content/uploads/2026/11/GOLD-Report-2027-FINAL-v1.1-20Nov2026_WMV.pdf), Chapter 2, Diagnosis, p. 23; [NICE NG115](https://surreyccg.res-systems.net/PAD//Content/Documents/2/NICE%20NG115%20COPD%20diagnosis%20and%20management%20updated%20Jul19.pdf?UID=4887724842025124143128), Recommendation 1.1.5 [2010] |
| Spirometry without obstruction can be used to exclude COPD. | Supported | [GOLD 2027](https://goldcopd.org/wp-content/uploads/2026/11/GOLD-Report-2027-FINAL-v1.1-20Nov2026_WMV.pdf), Chapter 2, Key points, p. 23; [Singh 2025](https://doi.org/10.1183/13993003.01603-2024), Section "GOLD recommendations" |
| Limit: a single ratio between 0.6 and 0.8 must be repeated before COPD is confirmed or excluded. | Supported | [GOLD 2027](https://goldcopd.org/wp-content/uploads/2026/11/GOLD-Report-2027-FINAL-v1.1-20Nov2026_WMV.pdf), Chapter 2, Spirometric criteria, p. 33; [Singh 2025](https://doi.org/10.1183/13993003.01603-2024), Section "GOLD recommendations" |
| Limit: in younger people with typical symptoms a ratio above 0.7 does not end the question. | Supported | [NICE NG115](https://surreyccg.res-systems.net/PAD//Content/Documents/2/NICE%20NG115%20COPD%20diagnosis%20and%20management%20updated%20Jul19.pdf?UID=4887724842025124143128), Recommendation 1.1.7 [2010]; [GOLD 2027](https://goldcopd.org/wp-content/uploads/2026/11/GOLD-Report-2027-FINAL-v1.1-20Nov2026_WMV.pdf), Chapter 2, Spirometric criteria, p. 33 |
| A person with smoke exposure, symptoms and a normal ratio has 'pre-COPD', which is not COPD. | Supported | [GOLD 2027](https://goldcopd.org/wp-content/uploads/2026/11/GOLD-Report-2027-FINAL-v1.1-20Nov2026_WMV.pdf), Chapter 1, Pre-COPD, p. 14; [Healio 2027](https://www.healio.com/news/pulmonology/20261109/2027-gold-report-discusses-ct-use-nonpharmacological-treatments-cvd-in-copd), Report on the GOLD 2027 presentation |
| Limit: a 2025 research proposal calls some people without airflow obstruction COPD on symptoms and CT; GOLD 2027 does not adopt it. | Supported | [COPDGene 2025 Diagnosis Working Group 2025](https://doi.org/10.1001/jama.2025.7358), Abstract, Results; [GOLD 2027](https://goldcopd.org/wp-content/uploads/2026/11/GOLD-Report-2027-FINAL-v1.1-20Nov2026_WMV.pdf), Chapter 2, Diagnosis, p. 23 |

### Obstructive sleep apnoea (OSA) excluded

| Fact | Check | Read in |
| --- | --- | --- |
| Obstructive sleep apnoea needs at least 5 obstructive events per hour with symptoms, or at least 15 without. | Supported | [Kapur 2017](https://doi.org/10.5664/jcsm.6506), Introduction, p. 480 (quoting ICSD-3); [Diagnosis and Treatment of Obstructive Sleep Apnea in Adults 2016](https://www.aafp.org/pubs/afp/issues/2016/0901/p355.html), Section "Polysomnography" |
| Polysomnography is the standard test. | Supported | [Kapur 2017](https://doi.org/10.5664/jcsm.6506), Good practice statements, p. 479; [Diagnosis and Treatment of Obstructive Sleep Apnea in Adults 2016](https://www.aafp.org/pubs/afp/issues/2016/0901/p355.html), SORT: Key recommendations for practice |
| Limit: if suspicion stays high after a negative polysomnogram, a second one should be considered. | Supported | [Kapur 2017](https://doi.org/10.5664/jcsm.6506), Recommendation 6 (weak), p. 479; [Lechat 2022](https://doi.org/10.1164/rccm.202107-1761OC), Results, "Likelihood of OSA Misclassification" |
| Limit: a single negative home sleep test does not exclude sleep apnoea; polysomnography must follow. | Supported | [Kapur 2017](https://doi.org/10.5664/jcsm.6506), Recommendation 3 (strong), p. 479 |
| Limit: the AHI leaves out respiratory effort-related arousals, which the definition counts. | Supported | [Kapur 2017](https://doi.org/10.5664/jcsm.6506), Introduction, p. 480; [US Preventive Services Task Force 2022](https://uspstf.ahrq.gov/uspstf/recommendation/obstructive-sleep-apnea-in-adults-screening), Section "Definitions" |

### Acute calculous cholecystitis excluded

| Fact | Check | Read in |
| --- | --- | --- |
| Ultrasound is the first test and is accurate enough to exclude gallbladder stones. | Supported | [EASL Clinical Practice Guidelines on the prevention 2016](https://doi.org/10.1016/j.jhep.2016.03.005), Diagnosis of gallbladder stones, Imaging, p. 6; [ACR Appropriateness Criteria 2022](https://widionline.xray.ufl.edu/admin/getmedia/58d901ac-0e0b-4bde-9147-4f8d6089a631/Right-Upper-Quadrant-Pain.pdf), Variant 1, US Abdomen |
| Without typical imaging findings acute cholecystitis is not a definite diagnosis. | Supported | [Yokoe 2012](https://pmc.ncbi.nlm.nih.gov/articles/PMC3429769/), Table 4 (criteria kept unchanged in the 2018 edition); [Pisano 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7643471/), Section 1, statement 1.1 (strong) |
| In a patient with fever, right upper quadrant tenderness and raised white cells, a negative ultrasound alone removes acute cholecystitis from the working diagnosis (q133, q298). | Contradicted. **Corrected:** The expected answer now states that the fever and the tenderness still need a cause. The further imaging that excludes cholecystitis can be ordered. | [Yokoe 2012](https://pmc.ncbi.nlm.nih.gov/articles/PMC3429769/), Table 4; [Yokoe 2018](https://doi.org/10.1002/jhbp.515), Abstract; [ACR Appropriateness Criteria 2022](https://widionline.xray.ufl.edu/admin/getmedia/58d901ac-0e0b-4bde-9147-4f8d6089a631/Right-Upper-Quadrant-Pain.pdf), Summary of Recommendations, Variant 4 |
| Limit: ultrasound misses about 19 to 29 % of acute cholecystitis. | Supported | [Pisano 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7643471/), Section 1, comment on statement 1.3; [Huang 2023](https://doi.org/10.1186/s13017-023-00524-5), Abstract, Results |
| A gallbladder that looks normal on ultrasound makes acute gallbladder disease very unlikely. | Supported | [ACR Appropriateness Criteria 2022](https://widionline.xray.ufl.edu/admin/getmedia/58d901ac-0e0b-4bde-9147-4f8d6089a631/Right-Upper-Quadrant-Pain.pdf), Variant 2, US Abdomen; [Pisano 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7643471/), Section 1, comment on statement 1.3 |
| Limit: if stones are still strongly suspected after a negative ultrasound, endoscopic ultrasound or MRI follows; other causes need their own tests. | Supported | [EASL Clinical Practice Guidelines on the prevention 2016](https://doi.org/10.1016/j.jhep.2016.03.005), Diagnosis of gallbladder stones, Imaging (weak recommendation), p. 6; [NICE CG188](https://docs.bvsalud.org/biblioref/2021/05/1224277/gallstone-disease-diagnosis-and-management-pdf-35109819418309.pdf), Recommendation 1.1.4 |

### Depression excluded

| Fact | Check | Read in |
| --- | --- | --- |
| DSM-5: five or more symptoms in the same two weeks, one of them low mood or loss of interest. | Supported | [Depression 2018](https://www.aafp.org/pubs/afp/issues/2018/1015/p508.html), Table 6, Criterion A; [NICE NG222](https://www.rightdecisions.scot.nhs.uk/m/1839/nice-depression-in-adults-treatment-and-management.pdf), Terms used in this guideline: Depression |
| ICD-11: low mood or loss of interest most of the day, nearly every day, for at least two weeks, with at least five symptoms. | Supported | [NICE NG222](https://www.rightdecisions.scot.nhs.uk/m/1839/nice-depression-in-adults-treatment-and-management.pdf), Terms used in this guideline: Depression; [Haerter 2025](https://doi.org/10.1007/s00115-025-01877-9), Section "Diagnosis of depressive episodes" |
| The symptoms must cause distress or loss of function. | Supported | [Depression 2018](https://www.aafp.org/pubs/afp/issues/2018/1015/p508.html), Table 6, Criterion B; [NICE NG222](https://www.rightdecisions.scot.nhs.uk/m/1839/nice-depression-in-adults-treatment-and-management.pdf), Recommendation 1.2.6 |
| A positive screen or a single complaint is not a diagnosis; a clinical assessment decides. | Supported | [US Preventive Services Task Force 2023](https://uspstf.ahrq.gov/uspstf/recommendation/screening-depression-suicide-risk-adults), Section "Screening Tests"; [NICE NG222](https://www.rightdecisions.scot.nhs.uk/m/1839/nice-depression-in-adults-treatment-and-management.pdf), Recommendation 1.2.6 |
| Limit: NICE counts symptoms below the diagnostic threshold as 'less severe depression'. | Supported | [NICE NG222](https://www.rightdecisions.scot.nhs.uk/m/1839/nice-depression-in-adults-treatment-and-management.pdf), Terms used in this guideline: Less severe depression |
| Limit: people with such symptoms should be seen again in 2 to 4 weeks. | Supported | [NICE NG222](https://www.rightdecisions.scot.nhs.uk/m/1839/nice-depression-in-adults-treatment-and-management.pdf), Recommendation 1.5.1 |

## Other abnormal values in the questions

| Fact | Check | Read in |
| --- | --- | --- |
| Aldosterone 13.9 ng/dL with renin activity 0.66 ng/mL/h is a normal result, as q116 prints it. | Contradicted. **Corrected:** Aldosterone and renin are now both within the normal range where no disorder is present. | [Endocrine Society 2025](https://doi.org/10.1210/clinem/dgaf284), Recommendation 3, Technical remarks, "A positive screen"; [Balhara 2026](https://doi.org/10.1007/s11906-026-01399-y), Fig. 1, legend; [Park 2026](https://doi.org/10.3389/fendo.2026.1899618), Table 2, row ARR |
| A negative aldosterone suppression test rules out primary aldosteronism (q116). | Contradicted. **Kept:** The question also shows a normal aldosterone and renin. | [Endocrine Society 2025](https://doi.org/10.1210/clinem/dgaf284), Question 4, Summary of the evidence; [Endocrine Society 2025](https://doi.org/10.1210/clinem/dgaf284), Question 4, Justification |
| One FIB-4 limit of 1.3 fits all ages, as the questions use it. | Contradicted. **Corrected:** The limit is now 2.0 from the age of 65. | [EASL-EASD-EASO Clinical Practice Guidelines on the Management of Metabolic Dysfunction-Associated Steatotic Liver Disease 2024](https://doi.org/10.1159/000539371), Chapter "Screening, Case-Finding, Diagnosis and Monitoring", text after Fig. 2; [Newsome 2018](https://doi.org/10.1136/gutjnl-2017-314924), Figure 2, legend |
| Glucose 3.0 to 3.9 mmol/L is level 1 hypoglycaemia; below 3.0 is level 2 (q133: 3.03). | Supported | [Prince 2026](https://doi.org/10.1186/s12902-025-02144-3), Introduction; [Soga 2026](https://doi.org/10.1111/jdi.70275), Methods, "Continuous glucose monitoring" |
| A sulfonylurea is the first cause to think of, above all in an older person who eats less (q133). | Supported | [Cryer 2009](https://doi.org/10.1210/jc.2008-1410), Abstract; [Glimepiride tablets 2021](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=60e9397e-83b9-489e-9683-6f87e458bbaa), Section 5.1 Hypoglycemia |
| A sulfonylurea screen is positive in a patient who takes glimepiride every day (q133 shows it negative). | No source found. **Corrected:** The screen is now positive in a patient whose medicines include a sulfonylurea. | [Cryer 2009](https://doi.org/10.1210/jc.2008-1410), Abstract |
| ALT above five times the limit is not 'mild' and needs prompt work-up (q116: 8.7 times). | Supported | [Mildly Elevated Liver Transaminase Levels 2017](https://www.aafp.org/pubs/afp/issues/2017/1201/p709.html), Opening paragraph; [Newsome 2018](https://doi.org/10.1136/gutjnl-2017-314924), Figure 1, legend |
| Platelets below 100 without another cause suggest immune thrombocytopenia, a diagnosis of exclusion; above 50 there are usually no symptoms (q227: 71.95). | Supported | [Thrombocytopenia 2022](https://www.aafp.org/pubs/afp/issues/2022/0900/thrombocytopenia.html), Section "Immune Thrombocytopenia"; [Kashiwagi 2019](https://doi.org/10.1007/s12185-019-02790-z), Section "Diagnosis"; [Thrombocytopenia 2022](https://www.aafp.org/pubs/afp/issues/2022/0900/thrombocytopenia.html), Abstract |
| TSH up to about 5 mU/L is acceptable on levothyroxine at this age and does not explain tiredness (q227: 4.951 at about 72 years). | Supported | [Pearce 2013](https://doi.org/10.1159/000356507), Recommendation 22; [Stott 2017](https://doi.org/10.1056/NEJMoa1603825), Abstract, Conclusions |
| High glucose increases urine output at night and poor control is linked to daytime sleepiness (q080: HbA1c 9.3 %). | Supported | [Kim 2026](https://doi.org/10.4111/icu.20250261), Discussion; [Wondie 2024](https://doi.org/10.1038/s41598-024-81073-y), Discussion |
| LDL cholesterol 5.0 to 6.4 mmol/L alone gives 'possible familial hypercholesterolaemia', not the diagnosis (q019: 5.45). | Supported | [Nordestgaard 2013](https://doi.org/10.1093/eurheartj/eht273), Table 1, footnote |
| Poor sleep after starting a statin is not an established drug effect (q239). | Supported | [Cholesterol Treatment Trialists' Collaboration 2026](https://doi.org/10.1016/S0140-6736(25)01578-8), Abstract, Interpretation |
