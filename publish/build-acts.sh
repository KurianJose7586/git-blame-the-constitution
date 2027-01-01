#!/bin/sh
# A repository for each central Act we hold a footnoted consolidation of, rebuilt from its footnotes, in out/acts/.
# Local only: the texts are other bodies', and their reuse isn't cleared (PLAN.md 8). Needs sources/ and the texts
# ingest/pdf.py made from them.
#
#     sh publish/build-acts.sh [NAME ...]
set -eu
export PYTHONUTF8=1
mkdir -p out/acts
build() {  # name, title, date of assent, text, the text's source
    case " $names " in *" $1 "* | "  ") ;; *) return 0 ;; esac
    (
        rm -rf "out/acts/$1"
        uv run engine/rebuild.py --act "$2" "$3" "$4" "out/acts/$1.yaml" "$5" &&
            uv run publish/build_repo.py "out/acts/$1.yaml" "out/acts/$1"
    ) > "out/acts/$1.log" 2>&1 || echo "$1 failed: see out/acts/$1.log" &
}
names="$*"
# WIPO's old criminal laws misnumber their own footnotes on three pages (read by the markers in the text), and the
# Evidence Act's sets a marker against the wrong word and leaves out s. 86's dash
mend() {  # text, sed script
    sed -E "$2" "out/criminal/$1.txt" > "out/criminal/$1.mended.txt"
}
# The Tripura High Court's copies glue the page's number to its first line, and a few set a marker against the wrong word
thc() {  # text, sed script
    sed -E "s/\f[0-9]{1,3} ([0-9]+[A-Z]*\. )/\f\1/;${2:-}" "out/thc/$1.txt" > "out/thc/$1.mended.txt"
}
mend iea '/^3\. Ins\. by Act 18 of 1919/,/^9\. Cf\. the General Clauses/{s/^9\. /10. /;s/^8\. /9. /;s/^7\. /8. /;s/^6\. /7. /;s/^5\. /6. /;s/^4\. /5. /;s/^3\. /4. /};s/, threat or 2promise/, threat or2 promise/;s/^(86\. .*judicial records\.)  The Court/\1–– The Court/'
mend crpc 's/^3\. (Ins\. by s\. 3 and the Second Sch\., ibid\. \(w\.e\.f\. 10-1-1975\)\.)/2. \1/'
mend ipc 's/1\[17 “Government”/1[17. “Government”/;/^5\. Subs\. by Act 26 of 1955.*transportation for life/{N;s/^(5\. [^\n]*)\n(4\. [^\n]*)$/\2\n\1/}'
for k in cpa1986 hama hmga ida larr pitndps pmla rpa1951 rte telegraph uapa water; do thc $k; done
thc contract 's/injury2caused/injury2 caused/'
thc cpc 's/^12\. Bar to further suit —/12. Bar to further suit.—/;s/^([0-9]+[A-Z]*) \. /\1. /;s/Commercial C3ourt/Commercial 3Court/'
thc drugs '/^33-O\. Power to amend First Schedule\.—/,/^be amended accordingly\./s/^(be amended accordingly\.) *$/\1]/;s/^(drugs confiscated, whichever, is more\])\. *$/\1.]/'  # Chapter IVA's bracket and s. 33J's
thc gwa 's/in the 1Code/in the1 Code/;s/by 1notification/by1 notification/;s/in the 9 Code/in the9 Code/;s/of the 2Code of Criminal/of the2 Code of Criminal/'
thc rpa1950 '/^ *1\. +The President of India/,/^ *13\. +Parliamentary/s/^ *([0-9]+)\. +/(\1) /'  # a list inside note 1
thc wages 's/date5as/date5 as/'
# WIPO's copies number one page's notes 1, 1, 2 for 1, 2, 3 (Arbitration, s. 31A) and 3, 1, ... 5 for 1 to 6 (Companies, s. 454A)
sed -E 's/^1(\. Subs\. by Act 3 of 2016, s\. 16, for sub-section \(8\))/2\1/;s/^2(\. Ins\. by s\.17, ibid\. \(w\.e\.f\. 23-10-2015\))/3\1/' out/arbitration/wipo-2021.txt > out/arbitration/wipo-2021.mended.txt
awk '/^3\. Ins\. by Act 29 of 2020, s\. 65 \(w\.e\.f\. 22-1-2021\)/{n=1; sub(/^3/,1); print; next} n&&/^[1-5]\. /{sub(/^[1-5]/,substr($0,1,1)+1)} /\f/{n=0} 1' out/t20/companies/consolidated-wipo-2021.txt > out/t20/companies/consolidated-wipo-2021.mended.txt
# Text copies from other official sites (out/more/, 1 Jan 2027)
more() {  # text, sed script
    sed -E "s/\f[0-9]{1,3} ([0-9]+[A-Z]*\. )/\f\1/;${2:-}" "out/more/$1.txt" > "out/more/$1.mended.txt"
}
for k in fema limitation pca seniors sma sra; do more $k; done
more succession '/^1\. Rep\. partly by Act 39 of 1925, and finally by Act 1 of 1938\. *$/d'  # no marker on its pages, so s. 195's 1 was taken for one
more hma 's/^An act to amend/An Act to amend/'
# Typed with loose spaces; note 1 to s. 58 says 1920 for 1929 (notes 2 to 4, the same s. 19, and the rest of the Act)
more tpa 's/ \.—/.—/;s/^([0-9]+ ?\[ ?)?([0-9]+[A-Z]*) \. ?/\1\2. /;s/^1\. Ad d e d .*/1. Added by Act 20 of 1929, s. 19./;s/^2 \.  I n s .*/2. Ins. by s. 19, ibid./;s/^1\.9\.1984 vide/1-9-1984 vide/;s/^3\(0 \./3(i)./;s/^5\.The Act/5. The Act/;s/Itextends 2 in/It extends2 in/;s/becalled/be called/;s/Itshallcome|It shallcome/It shall come/;s/iscompetent/is competent/;s/transferof/transfer of/;s/CHAPTER II 1 *$/CHAPTER II1/;s/^(Suits for foreclosure, sale or redemptions|Foreclosure and sale|Attachment of mortgaged property) 4 *$/\14/;s/^297 ?\. \[A pplication/2[97. [Application/;s/^7\[130A\. Transfer of policy of marine insurance\./130A. [Transfer of policy of marine insurance.7/'
wipo=https://www.wipo.int/wipolex/en/legislation/details
ic=https://indiacode.gov.in/server/api/core/bitstreams
build aadhaar-act "The Aadhaar (Targeted Delivery of Financial and Other Subsidies, Benefits and Services) Act, 2016" 2016-03-25 out/t20/aadhaar/consolidated-uidai.txt https://uidai.gov.in/en/aadhaar-act
build arbitration-act "The Arbitration and Conciliation Act, 1996" 1996-08-16 out/arbitration/wipo-2021.mended.txt $wipo/22984
build biological-diversity-act "The Biological Diversity Act, 2002" 2003-02-05 out/t20/biodiversity/consolidated-indiacode-2025.txt $ic/bf308525-911d-4171-94b7-9ee3fe39707b/content
build companies-act "The Companies Act, 2013" 2013-08-29 out/t20/companies/consolidated-wipo-2021.mended.txt $wipo/23147
build code-of-criminal-procedure "The Code of Criminal Procedure, 1973" 1974-01-25 out/criminal/crpc.mended.txt $wipo/22983
build competition-act "The Competition Act, 2002" 2003-01-13 out/t20/competition/wipo-2023.txt $wipo/23150
build evidence-act "The Indian Evidence Act, 1872" 1872-03-15 out/criminal/iea.mended.txt $wipo/22985
build ibc "The Insolvency and Bankruptcy Code, 2016" 2016-05-28 out/ibc/consolidated-2021-08-12.txt https://ibbi.gov.in/uploads/legalframwork/2022-04-28-181717-r28jw-af0143991dbbd963f47def187e86517f.pdf
build it-act "The Information Technology Act, 2000" 2000-06-09 out/t20/it-act/consolidated-wipo-2023.txt $wipo/23164
wait
build penal-code "The Indian Penal Code, 1860" 1860-10-06 out/criminal/ipc.mended.txt $wipo/22981
build motor-vehicles-act "The Motor Vehicles Act, 1988" 1988-10-14 out/t20/mv-act/consolidated-indiacode-2026.txt $ic/a09c9061-bfb4-4e00-8192-3599a940601b/content
build negotiable-instruments-act "The Negotiable Instruments Act, 1881" 1881-12-09 out/t20/ni-act/consolidated-thc.txt "https://www.thc.nic.in/Central%20Governmental%20Acts/Negotiable%20Instruments%20Act,%201881.pdf"
build pocso-act "The Protection of Children from Sexual Offences Act, 2012" 2012-06-19 out/pocso/indiacode-2023.txt https://jharkhandhighcourt.nic.in/jjcpocso/act-rules/AA2012-32.pdf
build waqf-act "The Waqf Act, 1995" 1995-11-22 out/t20/waqf/consolidated-indiacode-2025.txt $ic/4a8f4e2a-7796-4569-bf82-f26a761a98b6/content
wait
build code-of-civil-procedure "The Code of Civil Procedure, 1908" 1908-03-21 out/thc/cpc.mended.txt "https://www.thc.nic.in/Central%20Governmental%20Acts/Code%20of%20Civil%20Procedure%201908.pdf"
build consumer-protection-act-1986 "The Consumer Protection Act, 1986" 1986-12-24 out/thc/cpa1986.mended.txt "https://www.thc.nic.in/Central%20Governmental%20Acts/Consumer%20Protection%20Act,%201986..pdf"
build contract-act "The Indian Contract Act, 1872" 1872-04-25 out/thc/contract.mended.txt "https://www.thc.nic.in/Central%20Governmental%20Acts/Indian%20Contract%20Act,%201872.pdf"
build drugs-and-cosmetics-act "The Drugs and Cosmetics Act, 1940" 1940-04-10 out/thc/drugs.mended.txt "https://www.thc.nic.in/Central%20Governmental%20Acts/Drugs%20and%20Cosmetics%20Act,%201940.pdf"
build guardians-and-wards-act "The Guardians and Wards Act, 1890" 1890-03-21 out/thc/gwa.mended.txt "https://www.thc.nic.in/Central%20Governmental%20Acts/Guardians%20and%20Wards%20Act,%201890.pdf"
build hindu-adoptions-act "The Hindu Adoptions and Maintenance Act, 1956" 1956-12-21 out/thc/hama.mended.txt "https://www.thc.nic.in/Central%20Governmental%20Acts/Hindu%20Adoptions%20and%20Maintenance%20Act,%201956.pdf"
build hindu-minority-act "The Hindu Minority and Guardianship Act, 1956" 1956-08-25 out/thc/hmga.mended.txt "https://www.thc.nic.in/Central%20Governmental%20Acts/Hindu%20Minority%20and%20Guardianship%20Act,%201956.pdf"
wait
build industrial-disputes-act "The Industrial Disputes Act, 1947" 1947-03-11 out/thc/ida.mended.txt "https://www.thc.nic.in/Central%20Governmental%20Acts/Industrial%20Disputes%20Act,%201947.pdf"
build land-acquisition-act-2013 "The Right to Fair Compensation and Transparency in Land Acquisition, Rehabilitation and Resettlement Act, 2013" 2013-09-26 out/thc/larr.mended.txt "https://www.thc.nic.in/Central%20Governmental%20Acts/Right%20to%20Fair%20Compensation%20and%20Transparency%20in%20Land%20Acquisition,%20Rehabilitation%20and%20Resettlement%20Act,%202013..pdf"
build narcotics-detention-act "The Prevention of Illicit Traffic in Narcotic Drugs and Psychotropic Substances Act, 1988" 1988-09-06 out/thc/pitndps.mended.txt "https://www.thc.nic.in/Central%20Governmental%20Acts/Prevention%20of%20Illicit%20Traffic%20in%20Narcotic%20Drugs%20and%20Psychotropic%20Substances%20Act,%201988.pdf"
build payment-of-wages-act "The Payment of Wages Act, 1936" 1936-04-23 out/thc/wages.mended.txt "https://www.thc.nic.in/Central%20Governmental%20Acts/Payment%20of%20Wages%20Act,%201936..pdf"
build money-laundering-act "The Prevention of Money-Laundering Act, 2002" 2003-01-17 out/thc/pmla.mended.txt "https://www.thc.nic.in/Central%20Governmental%20Acts/Prevention%20of%20Money-Laundering%20Act,%202002..pdf"
build representation-of-the-people-act-1950 "The Representation of the People Act, 1950" 1950-05-12 out/thc/rpa1950.mended.txt "https://www.thc.nic.in/Central%20Governmental%20Acts/Representation%20of%20the%20People%20Act,%201950.pdf"
wait
build representation-of-the-people-act-1951 "The Representation of the People Act, 1951" 1951-07-17 out/thc/rpa1951.mended.txt "https://www.thc.nic.in/Central%20Governmental%20Acts/Representation%20of%20the%20People%20Act,%201951.pdf"
build right-to-education-act "The Right of Children to Free and Compulsory Education Act, 2009" 2009-08-26 out/thc/rte.mended.txt "https://www.thc.nic.in/Central%20Governmental%20Acts/Right%20of%20Children%20to%20Free%20and%20Compulsory%20Education%20Act,%202009.pdf"
build telegraph-act "The Indian Telegraph Act, 1885" 1885-07-22 out/thc/telegraph.mended.txt "https://www.thc.nic.in/Central%20Governmental%20Acts/Indian%20Telegraph%20Act,%201885.pdf"
build unlawful-activities-act "The Unlawful Activities (Prevention) Act, 1967" 1967-12-30 out/thc/uapa.mended.txt "https://www.thc.nic.in/Central%20Governmental%20Acts/Unlawful%20Activities%20(Prevention)%20Act,%201967.pdf"
build water-act "The Water (Prevention and Control of Pollution) Act, 1974" 1974-03-23 out/thc/water.mended.txt "https://www.thc.nic.in/Central%20Governmental%20Acts/Water%20(Prevention%20and%20Ccontrol%20of%20Pollution)%20Act,%201974.pdf"
wait
sclsc=https://sclsc.gov.in/theme/front/pdf/ACTS%20FINAL
bhc=https://bombayhighcourt.gov.in/bhc/libweb/legislation/actc
build foreign-exchange-management-act "The Foreign Exchange Management Act, 1999" 1999-12-29 out/more/fema.mended.txt https://fifp.gov.in/Forms/FEMA_1999.pdf
build hindu-marriage-act "The Hindu Marriage Act, 1955" 1955-05-18 out/more/hma.mended.txt "$sclsc/THE%20HINDU%20MARRIAGE%20ACT,%201955.pdf"
build limitation-act "The Limitation Act, 1963" 1963-10-05 out/more/limitation.mended.txt "$sclsc/THE%20INDIAN%20LIMITATION%20ACT.pdf"
build prevention-of-corruption-act "The Prevention of Corruption Act, 1988" 1988-09-09 out/more/pca.mended.txt $bhc/1988.49.pdf
build senior-citizens-act "The Maintenance and Welfare of Parents and Senior Citizens Act, 2007" 2007-12-29 out/more/seniors.mended.txt $bhc/2007.56.pdf
wait
build special-marriage-act "The Special Marriage Act, 1954" 1954-10-09 out/more/sma.mended.txt "$sclsc/THE%20SPECIAL%20MARRIAGE%20ACT,%201954.pdf"
build specific-relief-act "The Specific Relief Act, 1963" 1963-12-13 out/more/sra.mended.txt "$sclsc/THE%20SPECIAL%20RELIEF%20ACT,%201963.pdf"
build succession-act "The Indian Succession Act, 1925" 1925-09-30 out/more/succession.mended.txt "$sclsc/THE%20INDIAN%20SUCCESSION%20ACT%201925.pdf"
build transfer-of-property-act "The Transfer of Property Act, 1882" 1882-02-17 out/more/tpa.mended.txt "https://www.thc.nic.in/Central%20Governmental%20Acts/Transfer%20of%20Property%20Act,%201882.pdf"
wait
tail -qn 2 out/acts/*.log
