1. Why doesn’t FAERS include the ISR number? Why did you introduce the new fields PRIMARYID and CASEVERSION into the Quarterly Data Extract?
ANSWER: While the previous Legacy AERS (LAERS) database was Individual Safety Report (ISR) based, the new FAERS database is Case/Version based. In LAERS, a Case consisted of one or more ISRs (Initial and Follow-up reports), and each ISR number represented a separate version of a case. A case could contain multiple ISRs, and the latest ISR represented the most current information about a particular case. (For example, Follow-up 1 would have the most up-to-date information about a case containing both an Initial ISR and a Follow-up 1 ISR).
FAERS will no longer use the ISR concept. Instead, each unique submission of a case received gets a version number (for example, Case# 1234567, Version 1). The first Version we receive (formerly called Initial) will be version 1; the second Version received (formerly called Follow-up 1) will be version 2, and so on. The latest version of a case represents the most current information about a particular Case. As a result, the FAERS QDE output files will always provide the latest, most current Version of a Case available at the time the QDE is run.
2. When I look at a case with multiple versions, I see data only from the latest version. Why is this?
ANSWER: It is possible that a case being updated during a specific quarter to add a subsequent version to the Case will not appear in the QDE output for that particular quarter if it is not yet completed when the QDE output files are prepared. This case will appear in a subsequent output, most likely the following quarter. We do not expect this scenario to affect a significant number of cases each quarter. Another scenario may occur where a version 2 of a case may result in not receiving a version 1 of the case. This would occur if version 1 is both received and updated within a quarter. In that case, only the latest, most current, version 2 will appear in the QDE extract. We expect this scenario to happen infrequently.
In exceptional circumstances, cases may not show up in the extract in which they are expected. The reason is the switch to a Case/Version based system and the version update process. In this situation the cases will show up in the next QDE extract. In each version of a case, users can search for when the initial version of a case was received by FDA by using the <receivedate> XML tag or the INIT_FDA_DATE ASCII field. The <receiptdate> XML tag or the FDA_RCVD_DATE field in ASCII contains the FDA received date of the individual Case.
3. Why do we have partial dates now instead of complete dates populated with 01 or 01/01 if partial in a case?
ANSWER: While Legacy extracts provided prior to FAERS forced day or month data (i.e., 201202 = 20120201 or 2012 = 20120101) where none was provided, FAERS extracts will provide only the exact data submitted in the case (i.e., 201202 = 201202 or 2012 = 2012). Therefore, partial dates may be present in certain date fields (for example, in XML: <drugstartdate>, <drugenddate> – in ASCII: START_DT, END_DT). We did this to increase data quality, as previously there was a loss of accuracy in some scenarios.
4. In LAERS, verbatim product information appeared in the ASCII file DOSE_VBM field. Why does it appear much less frequently in the FAERS extract?
ANSWER: In the old Legacy extract, we had a single field, DOSE_VBM, containing the verbatim text for dose, frequency, and route (if provided), exactly as it was entered on the report. In the new FAERS extract, four new fields, DOSE_AMT, DOSE_UNIT, DOSE_FREQ, and ROUTE capture the individual data elements for the dose, frequency, and route. The DOSE_VBM field will appear only if data cannot be completely captured in the distinct dose, frequency, and route fields.
5. Were any fields removed with the FAERS extracts?
ANSWER: Yes. We deleted three fields. The QDE will no longer include the following fields due to privacy and other guidelines.
CONFID DEATH_DT IMAGE
Please be sure to note these changes if you have been importing these fields from Legacy AERS into your database.
6. Why do I sometimes see large numeric values in the ASCII AGE field?
ANSWER: In the ASCII AGE field, users may occasionally encounter large numeric age values because some manufacturers submit the patient age in DAYS, even for adult patients. For example, a 30-year-old will be displayed as a 10,950-day-old. Users should note the AGE_UNIT (DY or YR) accompanying the large AGE value and account for ages not listed with the year (YR) age unit.
7. Why is legacy MedDRA data in all upper case, while new MedDRA data is in sentence (mixed) case?
ANSWER: When we transferred LAERS data into the FAERS database, it remained in all upper case (for example, PYREXIA); however, MedDRA terms added into FAERS after September 10, 2012, are in mixed case (for example, Pyrexia).
8. Does FDA use a drug dictionary?
ANSWER: The FAERS system does have a formal dictionary, but it is not publicly available. The primary source of the FDA dictionary is Structured Product Labeling (SPL). You can download data from SPL on the following Web page:
http://www.fda.gov/ForIndustry/DataStandards/StructuredProductLabeling/defaul t.htm
SPL drug names are available to the public at the following link:
http://elist.fda.gov/prpllr/public/query/
We do use other references that are not publicly available (for example, World Health Organization-Drug Dictionary (WHO-DD), NIH’s RxNorm, etc.)
You may notice more consistency in the drug and manufacturer data, as we are now relying less on the verbatim data and more on controlled vocabulary terms from our data dictionary.
9. What are the max field lengths specified in the ASC_NTS.doc based upon?
ANSWER: In the ASCII documentation we give the max FAERS field lengths of each field. This allows users to design their databases so that when they do an import, it will not fail because FDA data happens to be larger than the field length in their database. We get these max lengths by looking at the length of the field in the FAERS database that we extract the data from. This was done for the legacy system and we have done it the same way for the new QDE.
10. In the ASCII Demo file, why doesn’t FDA use the FOLL_SEQ field anymore?
ANSWER: In the past, we used the I_F_COD and the FOLL_SEQ fields to denote whether an ISR was an Initial or Follow-up and to denote the Follow-up number. FAERS is no longer ISR-based and is now based upon case versioning. We have introduced the CASEVERSION field for tracking the separate versions of a case in our new system. In the ASC_NTS file we have provided the field updates (see table sample below) for reference as QDE users revise their systems to accommodate this change. Under Legacy AERS, FOLL_SEQ was only populated for industry paper reports. In our new FAERS data extract, CASEVERSION is populated both industry paper and industry electronic reports. Voluntary reports from Healthcare providers and consumers do not have followup reports.

FOLL_SEQ NA

NA*

Demo

CASEVERSION* Demo

11. Why are country codes now showing up as abbreviations instead of full text in the ASCII Demo file (for example, “US” instead of “United States”)?

ANSWER: In an effort to standardize the country data, FDA is using ISO standard codes (3166-1) to display Reporter_Country data. Users should use the following links as a reference:

http://estri.ich.org/icsr/ICH_ICSR_Specification_V2-3.pdf http://www.iso.org/iso/home/standards/country_codes/iso-31661_decoding_table.htm

To support this greater standardization, users may need to update their legacy data to the latest codes.

12. How do I determine which drug is the primary suspect product?
ANSWER: In the ASCII extract users should use the field “ROLE_COD” to identify the primary suspect (PS) product as this field explicitly defines this data attribute.

ROLE_COD Code for drug's reported role in event. (See table below.)

CODE ---PS SS C I

MEANING_TEXT -----------Primary Suspect Drug Secondary Suspect Drug Concomitant Interacting
