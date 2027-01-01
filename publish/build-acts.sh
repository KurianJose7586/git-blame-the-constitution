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
mend iea '/^3\. Ins\. by Act 18 of 1919/,/^9\. Cf\. the General Clauses/{s/^9\. /10. /;s/^8\. /9. /;s/^7\. /8. /;s/^6\. /7. /;s/^5\. /6. /;s/^4\. /5. /;s/^3\. /4. /};s/, threat or 2promise/, threat or2 promise/;s/^(86\. .*judicial records\.)  The Court/\1–– The Court/'
mend crpc 's/^3\. (Ins\. by s\. 3 and the Second Sch\., ibid\. \(w\.e\.f\. 10-1-1975\)\.)/2. \1/'
mend ipc '/^5\. Subs\. by Act 26 of 1955.*transportation for life/{N;s/^(5\. [^\n]*)\n(4\. [^\n]*)$/\2\n\1/}'
wipo=https://www.wipo.int/wipolex/en/legislation/details
ic=https://indiacode.gov.in/server/api/core/bitstreams
build aadhaar-act "The Aadhaar (Targeted Delivery of Financial and Other Subsidies, Benefits and Services) Act, 2016" 2016-03-25 out/t20/aadhaar/consolidated-uidai.txt https://uidai.gov.in/en/aadhaar-act
build arbitration-act "The Arbitration and Conciliation Act, 1996" 1996-08-16 out/arbitration/wipo-2021.txt $wipo/22984
build biological-diversity-act "The Biological Diversity Act, 2002" 2003-02-05 out/t20/biodiversity/consolidated-indiacode-2025.txt $ic/bf308525-911d-4171-94b7-9ee3fe39707b/content
build companies-act "The Companies Act, 2013" 2013-08-29 out/t20/companies/consolidated-wipo-2021.txt $wipo/23147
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
tail -qn 2 out/acts/*.log
