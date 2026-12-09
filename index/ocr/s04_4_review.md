# S04.4 OCR 人工抽查（35 頁）

由 `python -m eval.ocr_review_sample` 產生（seed 2026）。三個抽樣層各 10 頁，另加表格頁（`table`，頁上有測試集表格圖）5 頁，每頁來自不同課程；重新產生時沿用 csv 裡已有的頁與已填的內容：雙欄（`two_column`，看閱讀順序）、低信心度（`low_conf`：平均信心度 < 0.75，或 ≥20% 的行低於 0.5）、連字（`ligature`：text_norm 有修復連字）。每頁也列出其他標籤（`split` 有一般斷字修復，如 `wi th` → `with`；`cjk` 有中文；`orient` 統計圖／時間軸頁以文字方向分類重跑並逐行取信心度較高者；`noisy` 低信心度行 ≥30% 的頁；圖類型 = 這頁上的測試集圖）。

請在 `s04_4_review.csv` 填寫：主要文字是否正確讀出、閱讀順序、連字修復是否正確、中英混排／小字／表格的問題、常見錯誤。下方 text_norm 依閱讀順序排列；⚠ 標記信心度低於 0.6 的行（建索引時排除）；表格頁另附依列與欄重建的格子。

## 已知限制（不再修正，抽查時不必重複記錄）

- 上下顛倒的軸標籤：文字方向分類重跑後仍有少數年份讀成倒轉的字串，例如 p19（16340_011）的 1980、1982 讀成 `0861`、`2860`（同頁 1984–2014 已正確）。維持現狀，不另做後處理。
- 沿圓弧彎曲的文字讀不到，例如 BM-cycle-046（8882_012）環上的六段文字；這類圖的 figure_ocr 沒有文字。
- 斷字修復只合併語料中有依據的情形；兩段都是常見單字時保留原樣（例如 `Ship ping`、`Ch ange`）。

## 抽查頁

| # | 頁 | 抽樣層 | 其他標籤 | 測試集圖 | 行數 | 平均信心度 | 低信心度行 | 連字修復 | 一般斷字修復 |
|---:|---|---|---|---|---:|---:|---:|---:|---:|
| 1 | [11876_001](#p1) | two_column | split, cjk | （前後頁） | 33 | 0.9605 | 0 | 0 | 8 |
| 2 | [21310_014](#p2) | two_column | split | （前後頁） | 28 | 0.9062 | 0 | 0 | 4 |
| 3 | [20146_020](#p3) | two_column | split | matrix | 19 | 0.9601 | 0 | 0 | 1 |
| 4 | [4815_005](#p4) | two_column | orient | pie_chart | 103 | 0.8979 | 7 | 0 | 0 |
| 5 | [11314_008](#p5) | two_column | ligature, cjk | flowchart | 26 | 0.8082 | 4 | 1 | 0 |
| 6 | [24_008](#p6) | two_column |  | （前後頁） | 26 | 0.8875 | 2 | 0 | 0 |
| 7 | [23979_022](#p7) | two_column |  | （前後頁） | 19 | 0.9687 | 0 | 0 | 0 |
| 8 | [19311_007](#p8) | two_column | low_conf, split, cjk, noisy | （前後頁） | 127 | 0.5075 | 69 | 0 | 2 |
| 9 | [12669_043](#p9) | two_column |  | （前後頁） | 26 | 0.9652 | 0 | 0 | 0 |
| 10 | [1430_012](#p10) | two_column | ligature | （前後頁） | 38 | 0.8997 | 0 | 1 | 0 |
| 11 | [17022_019](#p11) | low_conf | ligature, split, cjk, noisy | （前後頁） | 54 | 0.5997 | 25 | 1 | 2 |
| 12 | [12719_045](#p12) | low_conf |  | （前後頁） | 48 | 0.7059 | 4 | 0 | 0 |
| 13 | [1212_057](#p13) | low_conf | split, noisy | （前後頁） | 24 | 0.6161 | 11 | 0 | 2 |
| 14 | [9627_065](#p14) | low_conf | cjk, noisy | （前後頁） | 53 | 0.6322 | 19 | 0 | 0 |
| 15 | [4866_039](#p15) | low_conf |  | （前後頁） | 49 | 0.6605 | 11 | 0 | 0 |
| 16 | [19038_021](#p16) | low_conf |  | （前後頁） | 80 | 0.6888 | 10 | 0 | 0 |
| 17 | [822_043](#p17) | low_conf |  | （前後頁） | 15 | 0.8154 | 3 | 0 | 0 |
| 18 | [5724_040](#p18) | low_conf | orient | line_chart | 27 | 0.9433 | 2 | 0 | 0 |
| 19 | [16340_011](#p19) | low_conf | orient | line_chart | 42 | 0.9304 | 2 | 0 | 0 |
| 20 | [4982_038](#p20) | low_conf |  | （前後頁） | 85 | 0.8268 | 17 | 0 | 0 |
| 21 | [10892_009](#p21) | ligature | split, cjk | cycle | 19 | 0.9357 | 1 | 1 | 2 |
| 22 | [5762_043](#p22) | ligature | two_column, split | （前後頁） | 18 | 0.9685 | 0 | 1 | 3 |
| 23 | [19708_007](#p23) | ligature |  | （前後頁） | 45 | 0.896 | 6 | 1 | 0 |
| 24 | [20893_030](#p24) | ligature | split | flowchart | 122 | 0.9549 | 0 | 1 | 6 |
| 25 | [8420_022](#p25) | ligature |  | （前後頁） | 99 | 0.9699 | 0 | 2 | 0 |
| 26 | [3953_031](#p26) | ligature | split | （前後頁） | 44 | 0.9591 | 0 | 1 | 1 |
| 27 | [24540_003](#p27) | ligature | split | （前後頁） | 38 | 0.9477 | 0 | 3 | 9 |
| 28 | [3496_001](#p28) | ligature | split | （前後頁） | 42 | 0.9469 | 0 | 1 | 9 |
| 29 | [16199_011](#p29) | ligature |  | （前後頁） | 12 | 0.9491 | 0 | 3 | 0 |
| 30 | [3887_004](#p30) | ligature | split | flowchart | 25 | 0.9798 | 0 | 1 | 1 |
| 31 | [17859_053](#p31) | table |  | table | 86 | 0.9636 | 0 | 0 | 0 |
| 32 | [15769_006](#p32) | table | split | table | 22 | 0.9662 | 0 | 0 | 1 |
| 33 | [365_005](#p33) | table |  | table | 36 | 0.9812 | 0 | 0 | 0 |
| 34 | [24883_008](#p34) | table | split | table | 54 | 0.9563 | 0 | 0 | 4 |
| 35 | [21072_007](#p35) | table | split | table | 26 | 0.9559 | 0 | 0 | 6 |

<a id="p1"></a>
## 1. 11876_001（two_column）

標籤：two_column, split, cjk；片段 11876_001-011；720×540；欄數判定 two_column=True

<img src="../../images/final_images/11876_001.jpg" width="640">

一般斷字修復：`Te am` → `Team`、`go als` → `goals`、`En ables` → `Enables`、`En sures` → `Ensures`、`ch allenges` → `challenges`、`flexib ility` → `flexibility`、`candid ates` → `candidates`、`sen se` → `sense`

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.98  Member Development Benefits
  0.98  Focused in Talent Management and members development brings benefits for team
  0.97  members, team leader and our organization.
  0.98  Team Member
  0.95  • It enables a process of aligning
  0.94  personal goals and needswith those
  0.98  oftheLC
  0.94  •Provides a clear short &long term
  1.00  focus
  0.97  Working through development
  0.97  actions increases chances of success
  0.93  in achieving aspired AlESEC career
  0.92  go al
  0.95  It encourages continuous learning,
  0.94  development & flexibility
  0.96  Increases motivation and
  1.00  satisfaction
  0.93  Provides a sense of achievement
  0.96  Team Leader
  0.96  Grows talent
  0.96  ·Increases retention as it encourages
  0.95  a sense of belonging and career
  1.00  longevity
  0.94  Enables resource planning
  0.91  Ensures a supply of talent into key
  1.00  roles
  0.98  Ensures access to Talent across
  0.97  AIESEC
  0.96  Helps overcome challenges with
  0.93  candidates orskills shortage forkey
  1.00  roles
  0.95  Focuses investment in learning
  0.94  AIESEC人
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Member Development Benefits
Focused in Talent Management and members development brings benefits for team
members, team leader and our organization.
Te am Member
Team Leader
• It enables a process of aligning
Grows talent
personal go als and needswith those
·Increases retention as it encourages
oftheLC
a sense of belonging and career
•Provides a clear short &long term
longevity
focus
 En ables resource planning
Working through development
 En sures a supply of talent into key
actions increases chances of success
roles
in achieving aspired AlESEC career
Ensures access to Talent across
go al
AIESEC
 It encourages continuous learning,
 Helps overcome ch allenges with
development & flexib ility
candid ates orskills shortage forkey
Increases motivation and
roles
satisfaction
Focuses investment in learning
Provides a sen se of achievement
AIESEC人
```
</details>

<a id="p2"></a>
## 2. 21310_014（two_column）

標籤：two_column, split；片段 21310_011-021；720×540；欄數判定 two_column=True

<img src="../../images/final_images/21310_014.jpg" width="640">

一般斷字修復：`wi th` → `with`、`estab lishes` → `establishes`、`va lue` → `value`、`Bu siness` → `Business`

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.97  Increasing Supplier, Reseller and End-User
  1.00  Value
  0.93  Envision— Enable— Execute with our proven SolutionsPath® methodology
  0.95  "Thanks to Avnet's HealthPath® University and Internship and
  0.92  the skills that we have been able to further develop with their
  0.94  collaboration,we have the in-depth healthcare industry
  0.92  knowledge that stands out to hospitals and medical facilities
  0.95  and that quickly establishes us as trusted advisors."
  0.96  Service delivery
  0.65  JefTeelervicepresidelverlica soiuonsLogicais
  0.93  Demand creation
  0.87  Strategic engagement & go-to-market strategy
  0.96  Training and enablement
  0.94  Analytks &market
  0.95  opportunity identification
  0.97  15
  0.89  Acceleratinq Your SuccessTM
  0.97  "We continue to invest in helping our channel partners
  0.87  deepen sklllsdellver value to cllents,and pursue new
  0.90  opportunities for growth.We see that commitment to
  0.91  growth reflectedin Avnet's resources and programs that
  0.88  they have developed to help IBM Business Partners sell
  0.92  complete solutions that meet the business needs of
  0.89  IBM's customers worldwide.Many of these programs
  0.91  are among the industry best practices for our channel."
  0.68  Rich Hume.geera manager.gioba business parnrer andmicmarkel
  0.84  organizalion,IM
  0.90  AVNET"
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Increasing Supplier, Reseller and End-User
Value
Envision— Enable— Execute with our proven SolutionsPath® methodology
"Thanks to Avnet's HealthPath® University and Internship and
the skills that we have been able to further develop wi th their
Service delivery
collaboration,we have the in-depth healthcare industry
knowledge that stands out to hospitals and medical facilities
and that quickly estab lishes us as trusted advisors."
JefTeelervicepresidelverlica soiuonsLogicais
Demand creation
Strategic engagement & go-to-market strategy
Training and enablement
"We continue to invest in helping our channel partners
deepen sklllsdellver va lue to cllents,and pursue new
opportunities for growth.We see that commitment to
growth reflectedin Avnet's resources and programs that
Analytks &market
they have developed to help IBM Bu siness Partners sell
opportunity identification
complete solutions that meet the business needs of
IBM's customers worldwide.Many of these programs
are among the industry best practices for our channel."
Rich Hume.geera manager.gioba business parnrer andmicmarkel
organizalion,IM
15
Acceleratinq Your SuccessTM
AVNET"
```
</details>

<a id="p3"></a>
## 3. 20146_020（two_column）

標籤：two_column, split；片段 20146_019-026；720×405；欄數判定 two_column=True

<img src="../../images/final_images/20146_020.jpg" width="640">

一般斷字修復：`Ma nagement` → `Management`

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.97  Competency specialization tracks
  1.00  Security
  0.96  Network Security
  0.96  Identity and Access
  1.00  Management
  1.00  Data
  1.00  Protection
  0.95  Systems Management
  0.96  Client Management
  0.94  Windows Server Management
  0.96  Performance Monitoring
  0.96  Virtualization and Cloud
  0.96  InforationManagement
  0.97  Database Management
  0.94  Business Intelligence/Data
  0.99  Analytics
  0.98  Application Data
  0.96  Dell World 2013
  0.79  DELL
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Competency specialization tracks
Security
Network Security
Data
Protection
Identity and Access
Management
Systems Ma nagement
InforationManagement
Client Management
Database Management
Windows Server Management
Business Intelligence/Data
Performance Monitoring
Analytics
Virtualization and Cloud
Application Data
Dell World 2013
DELL
```
</details>

<a id="p4"></a>
## 4. 4815_005（two_column）

標籤：two_column, orient；片段 4815_001-006；1024×768；欄數判定 two_column=True

<img src="../../images/final_images/4815_005.jpg" width="640">

<details open><summary>text_norm（閱讀順序）</summary>

```text
  1.00  The
  0.73  email
  1.00  experience.
  0.93  In this section:
  0.93  What makes a marketing email worth reading? What do people
  0.92  really think, and how can we improve the value of what we send?
  1.00  Tip
  0.87  #7:
  0.98  Don't
  0.99  waste
  1.00  time
  0.73  on
  1.00  trivial
  1.00  things
  0.93  >38%ofrespondents indicated that relevance to their job or
  0.96  current project is the
  0.99  deciding
  0.92  factorwhen deciding to reada
  0.97  marketing email
  0.99  4%
  1.00  9%
  1.00  5%
  1.00  6%
  1.00  10%
  1.00  29%
  1.00  38%
  0.93  Q: What makes a marketing email
  0.99  worth reading?
  0.99  Relevance
  0.99  Message
  0.97  Learning
  0.98  Timeliness
  0.98  Offers
  0.98  Nothing/5pam
  0.98  Other
  0.97  Tip #8: Solicit feedback
  0.92  Asking for candid feedback from your constituents can yield some powerful
  0.92  insights.When answering why people readmarketing emails these were
  0.98  sevenofourfavouriteresponses:
  0.93  "I already receive too many e-mails.
  0.90  Ifl am interested in a product,I will
  0.96  research it myself."
  0.94  "Being direct. What are you selling,
  0.93  and what is in it for me.
  0.96  "am more interested in technologies
  0.95  than specific products.
  0.94  "enjoy reading articles from those
  0.95  that have applied their topic in the
  0.94  field and is not product biased."
  0.96  "You have about 2 sentences
  0.95  to catch my attention.
  0.90  "lf it's a new feature or version of
  0.92  something i've purchased in the past."
  0.92  "Only when it proposes to solve a
  0.94  problem currently on my plate."
  0.95  What really makes a
  0.99  marketing email
  0.98  worth reading?
  0.97  This wordle shows
  0.98  the most common
  0.97  terms from over
  0.94  1, 400 unique
  0.97  answers.
  0.80  2010 Soflhoice Corporalion
  0.90  bushess
⚠ 0.08  0
  1.00  interest
  0.99  product
  0.97  interested
  0.99  much
⚠ 0.28  606cnE
  0.64  jab
  0.97  relevanttopic
  0.89  atbention
  0.98  company
  0.80  line
  0.76  content
⚠ 0.49  wrout ono
  0.79  usefultopies
  0.98  timely
  0.68  To
  0.97  products
⚠ 0.52  lecnthe
  0.99  marketing
  0.99  current
  0.99  information
  0.91  currenty
  0.98  new
  1.00  short
  0.98  needs
⚠ 0.41  d
  0.99  content
  1.00  related
  0.79  use
  1.00  read
  0.98  technology
⚠ 0.44  neesong
⚠ 0.28  MTnO
  0.99  point
⚠ 0.41  cooa
  0.95  need
  0.99  email
  0.80  lwiller.com/solichoicewww.soflchoice.com|crealive@soflchoice.om
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
In this section:
The
email
experience.
What makes a marketing email worth reading? What do people
really think, and how can we improve the value of what we send?
Tip
#7:
Don't
waste
time
on
trivial
things
Tip #8: Solicit feedback
>38%ofrespondents indicated that relevance to their job or
Asking for candid feedback from your constituents can yield some powerful
current project is the
deciding
factorwhen deciding to reada
insights.When answering why people readmarketing emails these were
marketing email
sevenofourfavouriteresponses:
"I already receive too many e-mails.
"enjoy reading articles from those
Q: What makes a marketing email
Ifl am interested in a product,I will
that have applied their topic in the
4%
9%
worth reading?
research it myself."
field and is not product biased."
5%
6%
38%
Relevance
"Being direct. What are you selling,
"You have about 2 sentences
10%
Message
Learning
and what is in it for me.
to catch my attention.
29%
Timeliness
Offers
"am more interested in technologies
than specific products.
something i've purchased in the past."
"lf it's a new feature or version of
Nothing/5pam
Other
"Only when it proposes to solve a
problem currently on my plate."
interest
bushess
product
much
What really makes a
0
interested
606cnE
jab
marketing email
relevanttopic
worth reading?
atbention
This wordle shows
company
line
content
wrout ono
usefultopies
timely
To
lecnthe
current
the most common
products
marketing
information
terms from over
1, 400 unique
currenty
new
short
needs
content
related
d
answers.
use
read
technology
neesong
point
cooa
need
email
MTnO
2010 Soflhoice Corporalion
lwiller.com/solichoicewww.soflchoice.com|crealive@soflchoice.om
```
</details>

<a id="p5"></a>
## 5. 11314_008（two_column）

標籤：two_column, ligature, cjk；片段 11314_007-014；720×540；欄數判定 two_column=True

<img src="../../images/final_images/11314_008.jpg" width="640">

連字修復：`extra ction` → `extraction`

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.95  Approach- creating digitalpersonas
  0.76  SociolmEdia
  0.97  Identify your key
  0.97  markets/GEOs
  0.96  Identify most relevant profiles
  0.96  mapped to segments defined
  0.99  Collect
  0.99  Analyze
⚠ 0.21  2
  0.94  Set business rules and
  0.97  logicfordata extraction
  0.96  from social platforms
  0.97  Index
  0.99  Deliver
⚠ 0.13  :
  0.93  Solr
  0.95  Create and present personas and
  0.95  consumer profiles
  0.96  bluecean
  0.61  ak.adxu
⚠ 0.23  2
⚠ 0.58  p
⚠ 0.28  有
  0.94  Initiate data extraction from social platforms
  0.94  Run process and businesslogic for auto segmentation
  0.90  2015 Blueocean Ma rketIntelligence
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Approach- creating digitalpersonas
SociolmEdia
2
Identify your key
Identify most relevant profiles
Set business rules and
markets/GEOs
mapped to segments defined
logicfordata extraction
from social platforms
Collect
Analyze
Index
Deliver
:
Solr
2
p
有
Create and present personas and
Initiate data extra ction from social platforms
consumer profiles
Run process and businesslogic for auto segmentation
bluecean
ak.adxu
2015 Blueocean Ma rketIntelligence
```
</details>

<a id="p6"></a>
## 6. 24_008（two_column）

標籤：two_column；片段 24_001-010；720×540；欄數判定 two_column=True

<img src="../../images/final_images/24_008.jpg" width="640">

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.98  Major scope of the Workbook
  0.95  The 3 stage of a Startup
  0.97  Problem/Solution
  0.99  fit
  0.99  Product/Market
  1.00  fit
  0.86  Releren:Runnng LEANby Ash Maurya
  1.00  Scale
  0.97  Focus:Qualified learning
  0.99  Experiment:Pivoting
  0.97  Before Product/Marketfit
  0.96  Focus:Growth
  0.98  Experiment:Optimization
  0.99  AfterProduct/Marketfit
  0.97  Great fit
  0.94  Goodfit
  0.91  The mranual provided in BMSkit Tech was desiqned to support
  0.81  thosein the stagesprior toprodct/markettithowvc:thwcshl
  0.65  cn bsdlr paoducl/mar<c.i
  0.93  The workshees proviced in BMiSkit
  0.95  Tech was desiqned to make use of
  0.94  analysis,cxtracions and optimization
  0.94  of various indices
⚠ 0.43  1L0rC
⚠ 0.44  :--:1
⚠ 0.56  ):grd>g
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Major scope of the Workbook
The 3 stage of a Startup
Releren:Runnng LEANby Ash Maurya
Problem/Solution
fit
Product/Market
fit
Scale
Focus:Qualified learning
Focus:Growth
Experiment:Pivoting
Experiment:Optimization
Before Product/Marketfit
AfterProduct/Marketfit
Great fit
Goodfit
The mranual provided in BMSkit Tech was desiqned to support
The workshees proviced in BMiSkit
thosein the stagesprior toprodct/markettithowvc:thwcshl
Tech was desiqned to make use of
cn bsdlr paoducl/mar<c.i
analysis,cxtracions and optimization
of various indices
1L0rC
：--：1
):grd>g
```
</details>

<a id="p7"></a>
## 7. 23979_022（two_column）

標籤：two_column；片段 23979_021-025；842×595；欄數判定 two_column=True

<img src="../../images/final_images/23979_022.jpg" width="640">

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.95  COHiTEC
  0.92  2014 EDITION
  0.91  COHiTEC
  1.00  WEEKLYSCHEDULE
  0.96  2014 EDITION @ Lisbon
  0.97  Regular week
  1.00  Tuesdays
  0.98  TEC Session:14h30-16h30
  0.96  HiTEC Center week
  1.00  Thursdays
  0.98  TEC Session: 14h30 - 16h30
  0.98  Seminar: 16h30-18h30
  0.97  Teamwork & HiTEC Meetings:
  0.96  Teamwork:18h30-20h00
  0.93  16h30 - 20h00
  0.97  Mentor meeting: 19h00 - 20h00
  1.00  Fridays
  0.98  Teamwork & HiTEC Meetings:
  1.00  9h30-13h30
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
COHiTEC
COHiTEC
2014 EDITION
WEEKLYSCHEDULE
2014 EDITION @ Lisbon
Regular week
HiTEC Center week
Tuesdays
Thursdays
TEC Session:14h30-16h30
TEC Session: 14h30 - 16h30
Seminar: 16h30-18h30
Teamwork & HiTEC Meetings:
Teamwork：18h30-20h00
16h30 - 20h00
Mentor meeting: 19h00 - 20h00
Fridays
Teamwork & HiTEC Meetings:
9h30-13h30
```
</details>

<a id="p8"></a>
## 8. 19311_007（two_column）

標籤：two_column, low_conf, split, cjk, noisy；片段 19311_007-013；794×595；欄數判定 two_column=True

<img src="../../images/final_images/19311_007.jpg" width="640">

一般斷字修復：`custo mer` → `customer`、`co mplaints` → `complaints`

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.91  Product Portfolio - Quality
  0.98  Defineyourcontrolplansaccordingto
  0.99  quality standards
  0.94  • Checkthe key stages of your Process
  0.97  Manage yourqualitycontrols
  0.95  Treat non-co nformities, related to suppliers
  0.96  or customer complaints
  0.96  Follow the corrective actions and
  0.94  preventiveactions(CAPA)
  0.96  • Visualize and measure results in dashboards
⚠ 0.51  Areh-QRs-sas
⚠ 0.33  -
⚠ 0.49  xna
⚠ 0.53  Trar 1a
⚠ 0.49  77
⚠ 0.50  741.
⚠ 0.57  .204:.M
  0.75  :21542
⚠ 0.57  21542M
⚠ 0.43  212
⚠ 0.40  2002
⚠ 0.37  24
⚠ 0.53  225e
⚠ 0.59  21542
  0.70  21
  0.86  2
  0.69  21542
⚠ 0.57  2102
⚠ 0.58  :202
⚠ 0.28  N4
⚠ 0.56  22540129
  0.71  254120
⚠ 0.40  7oe
⚠ 0.36  wrraeg
⚠ 0.34  gody
  0.69  Wovangs
⚠ 0.29  9
⚠ 0.26  gy
⚠ 0.21  2
⚠ 0.26  9
⚠ 0.42  Wongs
⚠ 0.51  W-1
⚠ 0.58  Woye
⚠ 0.32  wy
⚠ 0.37  god
⚠ 0.48  2
⚠ 0.26  9
⚠ 0.53  woomtoge
  0.63  Wocane
⚠ 0.34  Wovx)>
⚠ 0.27  w
⚠ 0.44  Wrye
  0.64  Wouy
  0.68  Af
⚠ 0.60  Mode
⚠ 0.49  1012
⚠ 0.47  EHI2DGm:
⚠ 0.39  42
⚠ 0.35  ACR
⚠ 0.39  D
⚠ 0.54  7-1s1141x
⚠ 0.58  LM1206:
⚠ 0.41  ACE2
⚠ 0.35  CW
⚠ 0.56  CWTX
⚠ 0.52  N10 2
⚠ 0.54  LIS.
⚠ 0.47  APC2C
⚠ 0.32  ACWDD
⚠ 0.41  P
⚠ 0.53  CN1500
⚠ 0.50  10
⚠ 0.43  y
⚠ 0.58  2Cotarstexx
⚠ 0.21  2
⚠ 0.54  宋亿:
⚠ 0.58  y
⚠ 0.31  m
⚠ 0.39  Cdn1x
⚠ 0.51  5
⚠ 0.47  >pyo
⚠ 0.42  a
⚠ 0.30  2
⚠ 0.54  hi
⚠ 0.30  NC
⚠ 0.26  N
⚠ 0.46  ate:x
⚠ 0.29  E
⚠ 0.19  vM
  0.84  2
⚠ 0.33  :
⚠ 0.24  心
⚠ 0.21  :
⚠ 0.58  0
⚠ 0.48  70
⚠ 0.46  0
  0.70  :
⚠ 0.45  :
  0.62  10
⚠ 0.19  7
  0.67  200
  0.79  :m
⚠ 0.34  :m
  0.89  200
⚠ 0.59  10
⚠ 0.36  ;5
  0.76  .00
⚠ 0.25  1n
⚠ 0.42  vncy
⚠ 0.27  1
⚠ 0.58  17y
⚠ 0.18  U
⚠ 0.24  5
⚠ 0.56  10
  0.70  17
⚠ 0.45  VC
⚠ 0.27  1003
⚠ 0.51  16cy
⚠ 0.41  vc)
⚠ 0.34  uncig
⚠ 0.27  1
⚠ 0.43  15C7
⚠ 0.29  ××
  0.84  15
⚠ 0.38  Tm Fmama
⚠ 0.46  Rake che loiate rieseemles wer se
  1.00  8
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Product Portfolio - Quality
Treat non-co nformities, related to suppliers
Defineyourcontrolplansaccordingto
quality standards
or custo mer co mplaints
Follow the corrective actions and
• Checkthe key stages of your Process
preventiveactions(CAPA)
Manage yourqualitycontrols
• Visualize and measure results in dashboards
Areh-QRs-sas
-
xna
Af
Trar 1a
77
741.
gody
wrraeg
7oe
Mode
EHI2DGm:
1012
10
y
vM
:
2
1n
.204:.M
Wovangs
42
心
:21542
21542M
9
gy
D
ACR
②Cotarstexx
②
0
:
1
vncy
Tm Fmama
212
2
7-1s1141x
宋亿：
70
24
2002
9
Wongs
LM1206:
ACE2
y
m
:
0
U
17y
××
225e
W-1
CW
Cdn1x
：
5
21542
Woye
CWTX
10
10
21
wy
N10 2
5
7
2
god
LIS.
>pyo
200
17
21542
2
9
APC2C
ACWDD
a
:m
1003
VC
Rake che loiate rieseemles wer se
2102
woomtoge
②
:m
16cy
15
:202
Wocane
P
200
N4
22540129
254120
Wovx)>
Wrye
Wouy
w
NC
N
CN1500
hi
ate:x
E
.00
;5
10
1
15C7
vc)
uncig
8
```
</details>

<a id="p9"></a>
## 9. 12669_043（two_column）

標籤：two_column；片段 12669_042-043；720×540；欄數判定 two_column=True

<img src="../../images/final_images/12669_043.jpg" width="640">

<details open><summary>text_norm（閱讀順序）</summary>

```text
  1.00  Career
  0.99  Model
  0.99  Overview
  1.00  Three
  0.98  Integrated Components
  0.99  Competencies
  0.94  Set of behaviors that differentiate
  0.98  outstanding performance
  0.99  Experiences
  0.97  Building blocks for
  0.96  learning and growth
  0.99  Career
  0.99  Stage
  0.97  Proffles
  0.98  (CSPs)
  0.98  What
  0.86  is
  0.99  expected
  0.93  current
  0.98  stage
  0.95  and howto
  0.96  get to next stage
  0.84  on
  0.98  chosen
  0.91  Career
  1.00  path
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Career
Model
Overview
Three
Integrated Components
Competencies
Experiences
Set of behaviors that differentiate
Building blocks for
outstanding performance
learning and growth
Career
Stage
Proffles
(CSPs)
What
is
expected
current
stage
and howto
get to next stage
on
chosen
Career
path
```
</details>

<a id="p10"></a>
## 10. 1430_012（two_column）

標籤：two_column, ligature；片段 1430_010-012；960×540；欄數判定 two_column=True

<img src="../../images/final_images/1430_012.jpg" width="640">

連字修復：`Conne ction` → `Connection`

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.98  Digital Insurance: It's about Customer
  1.00  Connections!
  1.00  67%
  0.88  of consumcrs aurveyed would be
  0.87  willing to hare a sensorattached to
  0.86  their cor or homeif it cou Id result
  0.90  in areduetion in prcmiums
  1.00  26%
  0.74  of consumers urveyed bought thei
  0.85  polieies onlfne (e.g.web or vla a
  0.95  mobile device)
  1.00  50%
  0.61  ofcunsumerserveyeuwuuld be
  0.86  preparod to provlde thefr tnsurer
  0.91  wih addittonal personal and
  0.69  lifestyle infnrmntinn tn enahle them
  0.92  to seek the best deal for relevant
  0.93  services on their behalf
  0.96  Source: PWC
  0.90  study
  0.95  "Insurance
  1.00  2020:The
  0.96  Digital Prize -
  1.00  Taking
  1.00  Customer
  0.97  Connection to
  0.92  the nextievel"
  1.00  71%
  0.89  of consumers surveved used some
  0.88  form of digitalresearch before
  0.86  buying fnsurance (e.g prlce
  0.64  eouri sociulmei)
  1.00  68%
  0.99  50%
  0.74  ofconxumerysurveyel would be
  0.82  of policies in the UK were bought online
  0.91  willing to download and use an app
  0.88  from thefr insurance provlder
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Digital Insurance: It's about Customer
Connections!
Source: PWC
study
"Insurance
67%
26%
50%
2020:The
Digital Prize -
of consumcrs aurveyed would be
of consumers urveyed bought thei
ofcunsumerserveyeuwuuld be
preparod to provlde thefr tnsurer
Taking
willing to hare a sensorattached to
their cor or homeif it cou Id result
polieies onlfne (e.g.web or vla a
mobile device)
wih addittonal personal and
lifestyle infnrmntinn tn enahle them
Customer
in areduetion in prcmiums
to seek the best deal for relevant
services on their behalf
Conne ction to
the nextievel"
71%
68%
50%
form of digitalresearch before
of consumers surveved used some
willing to download and use an app
ofconxumerysurveyel would be
of policies in the UK were bought online
eouri sociulmei)
buying fnsurance (e.g prlce
from thefr insurance provlder
```
</details>

<a id="p11"></a>
## 11. 17022_019（low_conf）

標籤：low_conf, ligature, split, cjk, noisy；片段 17022_017-022；720×540；欄數判定 two_column=False

<img src="../../images/final_images/17022_019.jpg" width="640">

連字修復：`eff ectively` → `effectively`

一般斷字修復：`philosop hy` → `philosophy`、`capi tal` → `capital`

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.99  Ochoa Project·Mine
  0.99  Mine Design
  0.97  EPC for slope and shaft
  0.93  Utilize both slope and shaft to
  0.96  maximize benefits of both
  0.94  "Super Section" operating philosophy
  0.87  —
  0.96  Concept used in coal industry
  0.97  Reduces capital and labor costs
  0.95  Hard rock continuous miners will
  0.93  effectively mine the ore
  0.94  Staged ventilation will minimize
  0.96  capital cost
  0.94  Mine design allows for easy expansion
  0.94  as required by market grow th
  1.00  20
  0.97  IC POTASH
⚠ 0.24  联
⚠ 0.51  2228288889
⚠ 0.46  228
⚠ 0.34  ET
  0.63  3
⚠ 0.23  交
  0.79  2
⚠ 0.12  0
⚠ 0.40  →
⚠ 0.40  S
⚠ 0.41  H
⚠ 0.44  X
⚠ 0.12  X
⚠ 0.46  5
⚠ 0.47  8
⚠ 0.25  9
⚠ 0.32  2
⚠ 0.19  多
  0.60  (0
⚠ 0.43  0
  0.70  C9
⚠ 0.34  1E8
⚠ 0.14  3
⚠ 0.16  8
⚠ 0.12  3
⚠ 0.29  の
⚠ 0.25  S
  0.98  2
⚠ 0.40  8
⚠ 0.52  16
  0.68  3
⚠ 0.32  S
⚠ 0.52  S
  0.99  2
  0.89  6
  0.62  4
⚠ 0.48  IC
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Ochoa Project·Mine
IC POTASH
联
2
Mine Design
ET
0
EPC for slope and shaft
3
→
S
H
Utilize both slope and shaft to
X
X
maximize benefits of both
2228288889
228
5
交
"Super Section" operating philosop hy
—
Concept used in coal industry
8
2
0
(0
Reduces capital and labor costs
多
Hard rock continuous miners will
9
C9
eff ectively mine the ore
Staged ventilation will minimize
の
capi tal cost
1E8
2
3
S
8
16
Mine design allows for easy expansion
as required by market grow th
3
3
S
S
8
2
6
4
IC
20
```
</details>

<a id="p12"></a>
## 12. 12719_045（low_conf）

標籤：low_conf；片段 12719_038-049；792×612；欄數判定 two_column=False

<img src="../../images/final_images/12719_045.jpg" width="640">

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.84  tsmo
  0.97  Participants in the Semiconductor Industry Value Chain
⚠ 0.29  Im
  0.71  Senukis
  0.62  lmagn
  0.65  Tuul Wennhn
  0.67  IP Yendore
  0.82  Semiconcuctoe
  0.65  Venwin(IIM
⚠ 0.56  Tmndirs
⚠ 0.60  Munaa
⚠ 0.50  Venkn's
  0.82  Cansumablca
  0.66  Fabic3a
  0.69  Semicnnedw.tw
  0.86  vendore
  0.71  Pleburore
  0.89  Manutoctunng
  0.91  ond Design
⚠ 0.40  Selc8e
⚠ 0.53  L5,UUM
  0.85  TeE and
  0.76  Parknging
⚠ 0.49  SR UiES
⚠ 0.53  SuLLUPA
⚠ 0.59  OEMe
⚠ 0.60  or Ms
  0.63  Equied
  0.68  DiiLuliun
  0.89  Chonncl
  0.71  ReL, VAR
  0.64  Dlrcol)
⚠ 0.52  SErNCE
  0.89  Pmuid
⚠ 0.46  HmYemanr
  0.71  CLe
  0.64  I'rowdars
  0.85  EU
  0.66  Eyipual
  0.68  Wendore
⚠ 0.50  1--mrlnpmpy-nn mh=i-n-mrhn
  0.62  ODt-_iiur=rOEiviin==rR-l=
  0.79  5ourcc:Gartncr(March2oo5)
  0.99  Profitable supply chain needs
  0.97  the ability to add value on a cost advantage, on differentiation.
  0.97  The structure changes periodically,
  0.98  depending on the degree of vertical integration that maximizes profits in time.
  0.94  The Proven Path to Success
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
tsmo
Participants in the Semiconductor Industry Value Chain
Senukis
Im
DiiLuliun
Equied
SuLLUPA
Chonncl
OEMe
ReL, VAR
Dlrcol)
lmagn
Pleburore
Tuul Wennhn
Semiconcuctoe
Venwin(IIM
or Ms
SErNCE
Pmuid
EU
IP Yendore
ond Design
Manutoctunng
Tmndirs
Semicnnedw.tw
Fabic3a
Selc8e
L5,UUM
HmYemanr
vendore
CLe
Munaa
I'rowdars
Venkn's
TeE and
Parknging
Cansumablca
SR UiES
Eyipual
Wendore
1--mrlnpmpy-nn mh=i-n-mrhn
ODt-_iiur=rOEiviin==rR-l=
5ourcc:Gartncr(March2oo5)
Profitable supply chain needs
the ability to add value on a cost advantage, on differentiation.
 The structure changes periodically,
depending on the degree of vertical integration that maximizes profits in time.
The Proven Path to Success
```
</details>

<a id="p13"></a>
## 13. 1212_057（low_conf）

標籤：low_conf, split, noisy；片段 1212_049-057；792×612；欄數判定 two_column=False

<img src="../../images/final_images/1212_057.jpg" width="640">

一般斷字修復：`Buil ding` → `Building`、`recommen dation` → `recommendation`

<details open><summary>text_norm（閱讀順序）</summary>

```text
  1.00  EMAKINA
  1.00  Objectives
  0.93  Recruit ermail addresses
  0.95  Increase sa es volume
  0.98  Customer loyalty
  0.98  Brand awareness
  0.99  Mechanics
  0.96  √
  0.99  Niche marketing
  1.00  Lead generation
  0.95  Traffic Building
  0.94  recommendation s
  0.99  Emakina
⚠ 0.14  W
⚠ 0.18  V
⚠ 0.18  cirern
⚠ 0.14  eae
⚠ 0.23  r ep
⚠ 0.27  enr
⚠ 0.21  eeeeeee
⚠ 0.17  eeaen
⚠ 0.23  ceereor eeeere
⚠ 0.25  eee e
⚠ 0.14  ee
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
EMAKINA
Objectives
Mechanics
Recruit ermail addresses
Increase sa es volume
√
Customer loyalty
Brand awareness
Traffic Buil ding
Lead generation
W
V
Niche marketing
Emakina
recommen dation s
cirern
eae
r ep
enr
eeeeeee
eeaen
ceereor eeeere
eee e
ee
```
</details>

<a id="p14"></a>
## 14. 9627_065（low_conf）

標籤：low_conf, cjk, noisy；片段 9627_064-070；792×612；欄數判定 two_column=False

<img src="../../images/final_images/9627_065.jpg" width="640">

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.98  Microsoft Feeds
  0.64  BEST
⚠ 0.14  1
  0.98  So,wecreated Feeds
  0.96  •Feeds is a social media aggregation tool conceived, designed and built by Wunderman
  0.97  for Microsoft's high-profile launch of Windows 7 (and Windows Server 2008 R2 and
  0.97  Exchange Server 2010)
  0.92  • If you have a blog, video, tweetor photo relatedto their products,you're the starof the
  0.96  show, because Feeds is all about show-casing user-generated content
  1.00  66
⚠ 0.12  8
⚠ 0.32  F
⚠ 0.09  8
  0.61  O
⚠ 0.17  C
⚠ 0.12  用
⚠ 0.58  SU
  0.98  G
  0.94  R
⚠ 0.27  名
  0.98  B
  0.98  N
  0.80  R
  0.95  m
  0.69  ★
  0.82  曲
⚠ 0.48  ★
  0.95  B
  1.00  T
⚠ 0.06  N
⚠ 0.36  N
⚠ 0.54  Ak
⚠ 0.12  3
  1.00  D
  0.84  SD
  0.77  f
  0.86  up
⚠ 0.31  6
  0.72  +
⚠ 0.11  可
⚠ 0.09  国
  0.98  K
  0.72  H
⚠ 0.30  张
  0.84  P!
⚠ 0.30  E
⚠ 0.31  Q
  0.95  d
⚠ 0.14  ©
⚠ 0.05  器
  0.99  T
  0.76  *
  1.00  wunderman
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Microsoft Feeds
BEST
1
So,wecreated Feeds
•Feeds is a social media aggregation tool conceived, designed and built by Wunderman
for Microsoft's high-profile launch of Windows 7 (and Windows Server 2008 R2 and
Exchange Server 2010)
• If you have a blog, video, tweetor photo relatedto their products,you're the starof the
show, because Feeds is all about show-casing user-generated content
8
F
8
O
C
用
SU
G
R
名
B
N
R
曲
★
B
T
N
N
Ak
3
D
SD
f
up
6
+
可
国
K
H
m
★
张
P!
E
Q
d
©
器
T
*
66
wunderman
```
</details>

<a id="p15"></a>
## 15. 4866_039（low_conf）

標籤：low_conf；片段 4866_039-039；720×540；欄數判定 two_column=False

<img src="../../images/final_images/4866_039.jpg" width="640">

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.95  Mational
  0.97  Santo Domingo enters the ranking of
  0.99  sustainable cities
⚠ 0.52  Vetnesdy ta G 201 Hevews
  0.78  ★
⚠ 0.53  Oee ee San
  0.61  Deming: Is intrc 1t psticn of th lndexcts
⚠ 0.54  MMsyyl
⚠ 0.49  se Ue vevemno le st
⚠ 0.39  w
  0.66  Hes.and pr:mote chanesloa.
⚠ 0.42  c
⚠ 0.42  X:
⚠ 0.50  cn s pgdlar.s e
⚠ 0.58  t Harr In Chna Caraa Ih Vnucla and
⚠ 0.39  1w
  0.73  Sharc
⚠ 0.55  Hew YoUSo ul
  0.62  ParsInFranAstmamIntheNctoran
  0.63  0
  0.62  0
⚠ 0.51  cw
⚠ 0.56  Lan ar odue 24 eSee
⚠ 0.43  Nanla
⚠ 0.55  x
  0.71  1.
⚠ 0.57  TE
⚠ 0.39  ry
  0.82  WKIILMUY:
  0.75  S
⚠ 0.36  rmng
⚠ 0.45  Wr3xeCtBoa(7
  0.89  HE
⚠ 0.45  N
⚠ 0.57  Hedr(1C7Montve1s)Cal(1C
⚠ 0.46  11
⚠ 0.57  Hn(114Gu121A
⚠ 0.58  Fcrakz12cc(12Rdnc133Ead13Bczn1LPz1an
⚠ 0.52  1
  0.93  ICCAResearch.Sales&MarketingProgramme
  0.91  Twitter:#RSMP15
  0.99  Worldwide:
  0.99  Dominican Republic
  0.96  Santo Domingo
  1.00  65th
  1.00  297th
  1.00  RSMP
⚠ 0.51  mii
  0.99  ICCA
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Mational
Santo Domingo enters the ranking of
sustainable cities
Worldwide:
Vetnesdy ta G 201 Hevews
★
Dominican Republic
65th
Oee ee San
Deming: Is intrc 1t psticn of th lndexcts
Santo Domingo
297th
MMsyyl 
 se Ue vevemno le st
w
Hes.and pr:mote chanesloa.
c
X:
cn s pgdlar.s e
t Harr In Chna Caraa Ih Vnucla and
1w
Sharc
Hew YoUSo ul
ParsInFranAstmamIntheNctoran
cw
0
0
Lan ar odue 24 eSee
 Nanla
x
1.
TE
ry
WKIILMUY:
S
rmng
Wr3xeCtBoa(7
HE
N
Hedr(1C7Montve1s）Cal(1C
11
Hn(114Gu121A
Fcrakz12cc(12Rdnc133Ead13Bczn1LPz1an
1
ICCAResearch.Sales&MarketingProgramme
RSMP
mii
Twitter:#RSMP15
ICCA
```
</details>

<a id="p16"></a>
## 16. 19038_021（low_conf）

標籤：low_conf；片段 19038_020-021；720×540；欄數判定 two_column=False

<img src="../../images/final_images/19038_021.jpg" width="640">

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.87  Publlc rolatlons
  0.93  orientation
  0.90  Examples of pulblic
  0.88  relatlons actlvity
  0.79  statfing
  0.91  Startup
  0.63  Mrtig cormyican
⚠ 0.47  [vef
  0.69  reetns
⚠ 0.59  sociseents
  0.68  Pinleulue
⚠ 0.55  rxdut/rv
⚠ 0.46  bches
⚠ 0.50  crpc
⚠ 0.55  1bueineas cands
  0.62  Whsi.
  0.84  Medle re alos
⚠ 0.43  .w
⚠ 0.43  Sresssorenercss
  0.80  Pbllcrelatons uncertaken as
  0.65  scmking:uli
  0.89  Grwth
  0.67  Marketin o non
  0.79  iteme communicatin
  0.64  Menie
  0.80  Jint promot ons
⚠ 0.56  Meda velalcas
  0.74  .nes rvienses
⚠ 0.39  Pe
  0.76  .facilty isits
  0.91  .reatures
⚠ 0.59  .CCusis
  0.80  teme commnicatin
  0.76  .lecfings
  0.80  .nlcetcards
  0.70  .il
  0.81  Pucllc reiaticns sceclallet
⚠ 0.46  x
  0.87  Matarity
  0.61  Moting corrcai
  0.85  Commnit relatins
  0.62  Inel cunci
  0.77  Financiel public relations
  0.68  Putli:aT
⚠ 0.57  Copul:sialresxl
  0.80  prcgramme
⚠ 0.51  l
  0.65  orarit,giig
⚠ 0.60  eplevueeng
  0.64  wnity pcts
  0.68  Invesloreations
⚠ 0.52  cty :nyhig
  0.72  sherenoler aisn
  0.85  Issuesmaraceret
⚠ 0.48  2g
  0.64  Interralmmuncaor
  0.71  ir
⚠ 0.50  employeεcorεeros
  0.83  ewsleters
  0.70  +crocr groupg
  0.87  Publlc relat ons cepartnent ard
⚠ 0.38  j
⚠ 0.54  A:hsgahcrcrnanrr sgintc wsardtn l
  0.83  Drcline
  0.74  Marketing communicoin
  0.80  Irvestorelatins
  0.70  Crisis g
⚠ 0.57  Meers an: aouton
  0.62  Iealmcai
  0.72  orkinEwitHRtohandk
⚠ 0.58  lasaednies cr
⚠ 0.58  r workingarrrgnerts
  0.77  Marketing comnicatin
⚠ 0.43  cslgmei
  0.83  Sucplier relat cne
⚠ 0.50  lcran
  0.79  Speciallspubl relsuors start
  0.96  Table 2.1 Example of how public relations activity may be structured at various
  0.97  stages of the organisational lifecycle
  0.95  Source:Tench&Yeomans,2009.25
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Startup
Grwth
Matarity
Drcline
Publlc rolatlons
Mrtig cormyican
Marketin o non
Moting corrcai
Marketing communicoin
orientation
iteme communicatin
Commnit relatins
Irvestorelatins
Inel cunci
Financiel public relations
Putli：aT
Examples of pulblic
[vef
Menie
Copul:sialresxl
Crisis g
relatlons actlvity
reetns
Jint promot ons
prcgramme
Meers an: aouton
Meda velalcas
l
Iealmcai
sociseents
.nes rvienses
orarit,giig
orkinEwitHRtohandk
Pinleulue
Pe
eplevueeng
lasaednies cr
rxdut/rv
.facilty isits
wnity pcts
r workingarrrgnerts
bches
.reatures
Invesloreations
Marketing comnicatin
crpc
.CCusis
cty :nyhig
cslgmei
1bueineas cands
teme commnicatin
sherenoler aisn
Sucplier relat cne
Whsi.
.lecfings
lcran
Medle re alos
.nlcetcards
Issuesmaraceret
.w
.il
2g
Sresssorenercss
Interralmmuncaor
ir
employeεcorεeros
ewsleters
+crocr groupg
statfing
Pbllcrelatons uncertaken as
Pucllc reiaticns sceclallet
Publlc relat ons cepartnent ard
Speciallspubl relsuors start
scmking:uli
x
j
A:hsgahcrcrnanrr sgintc wsardtn l
Table 2.1 Example of how public relations activity may be structured at various
stages of the organisational lifecycle
Source:Tench&Yeomans,2009.25
```
</details>

<a id="p17"></a>
## 17. 822_043（low_conf）

標籤：low_conf；片段 822_040-050；720×540；欄數判定 two_column=False

<img src="../../images/final_images/822_043.jpg" width="640">

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.98  Business Model Envelope (BME) Ecosystem
  0.98  MISSION/VISION
  0.92  Job To
  0.97  GetDone:
  1.00  Past
  0.99  Present
  0.99  Future
  0.98  Environment[Global]
  1.00  COMPLEMENTORS
⚠ 0.17  SENS
⚠ 0.16  SRRSSTEENOENRENSEEE
  0.93  COMPETIToRS[Incumbents:Substitutes;NewEntrants/Startups};ENEMIES
⚠ 0.42  O
  0.86  World-class Coaching on Appling the Ambidexterity Principle,StrategyPalette,and Ambidextrous Leadership Galaxy
  0.88  AmbidextrousGrowthStrategist.Dr.Rod King.rodkuhnhking@gmail.com &.http://businessmodels.ning.m &.@rodKuhnKng
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Business Model Envelope (BME) Ecosystem
MISSION/VISION
Job To
GetDone:
Past
Present
Future
Environment[Global]
COMPLEMENTORS
SENS
SRRSSTEENOENRENSEEE
COMPETIToRS[Incumbents:Substitutes;NewEntrants/Startups};ENEMIES
O
World-class Coaching on Appling the Ambidexterity Principle,StrategyPalette,and Ambidextrous Leadership Galaxy
AmbidextrousGrowthStrategist.Dr.Rod King.rodkuhnhking@gmail.com &.http://businessmodels.ning.m &.@rodKuhnKng
```
</details>

<a id="p18"></a>
## 18. 5724_040（low_conf）

標籤：orient；片段 5724_036-043；720×540；欄數判定 two_column=False

<img src="../../images/final_images/5724_040.jpg" width="640">

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.92  Experiment 2: Results vs. q - p
  1.00  15
  1.00  AP
  0.96  APwRALP/AP-roll
  0.96  AP-roll
  1.00  12
⚠ 0.24  eee eeere sae ee
⚠ 0.44  $(q\10$
  1.00  9
  1.00  6
  1.00  3
  0.96  0
  1.00  0.0-0.0   〔另一次辨識：00-00 0.93〕
  1.00  0.0-0.2   〔另一次辨識：20-0.0 0.55〕
  1.00  0.0-0.4   〔另一次辨識：00-0.0 0.50〕
  1.00  0.0-0.6   〔另一次辨識：90-0.0 0.86〕
  1.00  0.0-0.8   〔另一次辨識：80-0.0 0.84〕
  1.00  0.0-1.0   〔另一次辨識：0-00 0.59〕
  1.00  0.2-0.0   〔另一次辨識：0.0-00 0.46〕
  1.00  0.2-0.2   〔另一次辨識：2000 0.29〕
  1.00  0.2-0.4   〔另一次辨識：50-00 0.35〕
  1.00  0.2-0.6   〔另一次辨識：1.000 0.38〕
  1.00  0.2-0.8   〔另一次辨識：800 0.33〕
  1.00  0.4-0.0   〔另一次辨識：0040 0.55〕
  1.00  0.4-0.2   〔另一次辨識：3000 0.32〕
  1.00  0.4-0.4   〔另一次辨識：5000 0.30〕
  1.00  0.4-0.6   〔另一次辨識：9.000 0.51〕
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Experiment 2: Results vs. q - p
15
AP
APwRALP/AP-roll
AP-roll
12
eee eeere  sae ee
$(q\10$
9
6
3
0
0.0-0.0
0.0-0.2
0.0-0.4
0.0-0.6
0.0-0.8
0.0-1.0
0.2-0.0
0.2-0.2
0.2-0.4
0.2-0.6
0.2-0.8
0.4-0.0
0.4-0.2
0.4-0.4
0.4-0.6
```
</details>

<a id="p19"></a>
## 19. 16340_011（low_conf）

標籤：orient；片段 16340_011-011；720×540；欄數判定 two_column=False

<img src="../../images/final_images/16340_011.jpg" width="640">

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.96  Boards and Tissue consumption continue to grow— P&W
  0.97  flattening alarmingly, while newsprint continues to decline
  0.91  World consumption of newsprintissue,p&w & boards1980-2015
  1.00  220000
  0.99  200000
  1.00  180000
  1.00  160000
  1.00  140000
⚠ 0.19  So0OT
  1.00  120000
  1.00  100000
  1.00  80000
  1.00  60000
  1.00  40000
  1.00  20000
  0.96  0
  0.81  0861
⚠ 0.39  2860
  1.00  1984   〔另一次辨識：5860 0.44〕
  1.00  1986   〔另一次辨識：9861 0.90〕
  1.00  1988   〔另一次辨識：886T 0.93〕
  1.00  1990   〔另一次辨識：0661 0.68〕
  1.00  1992   〔另一次辨識：2661 0.55〕
  1.00  1994   〔另一次辨識：5665 0.26〕
  1.00  1996   〔另一次辨識：966 0.97〕
  1.00  1998   〔另一次辨識：866T 0.92〕
⚠ 0.56  2000
  1.00  2002   〔另一次辨識：2000 0.44〕
  1.00  2004   〔另一次辨識：0000 0.36〕
  1.00  2006   〔另一次辨識：2000 0.56〕
  1.00  2008   〔另一次辨識：8000 0.68〕
  1.00  2010   〔另一次辨識：2000 0.41〕
  1.00  2012   〔另一次辨識：2000 0.37〕
  1.00  2014   〔另一次辨識：0000 0.34〕
  0.99  Newsprint   〔另一次辨識：udsmn 0.22〕
  0.98  P&W   〔另一次辨識：M8d 0.64〕
  1.00  Boards
  0.99  Tissue
  1.00  12
  0.67  Meo
  0.74  Soue:Poyry 2011 data
  1.00  metso
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Boards and Tissue consumption continue to grow— P&W
flattening alarmingly, while newsprint continues to decline
World consumption of newsprintissue,p&w & boards1980-2015
220000
200000
180000
160000
140000
So0OT
120000
100000
80000
60000
40000
20000
0
0861
2860
1984
1986
1988
1990
1992
1994
1996
1998
2000
2002
2004
2006
2008
2010
2012
2014
Newsprint
P&W
Boards
Tissue
12
Meo
Soue:Poyry 2011 data
metso
```
</details>

<a id="p20"></a>
## 20. 4982_038（low_conf）

標籤：low_conf；片段 4982_035-038；1024×768；欄數判定 two_column=False

<img src="../../images/final_images/4982_038.jpg" width="640">

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.96  ScaledAgile Framework BigPicture
  0.94  Leffingwell, LLC.
  0.99  Investment
  0.99  Themes
  0.99  Portfolio
  0.99  Managers
⚠ 0.23  Berre
  0.99  Kanban
  0.99  Kanban
  0.99  Portfolio
  0.99  Vision
  0.99  Architectural
  0.99  Runway
  0.98  Epic1
  0.99  Epic3
  0.99  Epic2
  0.99  Epic4
  0.97  Epics span
  1.00  releases
⚠ 0.17  rie
  1.00  Architecture
  1.00  evolves
  1.00  continuously
  1.00  Roadmap
  0.99  Vision
  0.99  Product
  0.99  Managers
  0.96  Release Mgt Team
  0.97  Release Planning
  0.97  Systems,applications, products
⚠ 0.25  Boreer seeee
  0.94  NFRS
  1.00  Releasethemeandobjectives
  0.97  System Team
  0.97  Feature 1
  0.95  Arch 1
⚠ 0.29  ee ree eer
⚠ 0.21  rearree
⚠ 0.27  eee errr
  0.98  Nonfunctional
  0.96  Feature 2
  0.99  requirements
  0.96  NFRs
  0.99  Agile Teams
  0.93  (5-10 typical)
  1.00  Developers
  0.98  &Testers
  1.00  Product
  0.99  Owner
  1.00  Scrum/Agile
  1.00  Master
  1.00  Featuresandcomponents
  1.00  Stories
⚠ 0.26  oeer see
⚠ 0.15  eeie
⚠ 0.12  i
  0.93  NFRS
  0.97  H
  0.99  Stories
⚠ 0.22  arereae
⚠ 0.32  ueld
⚠ 0.15  coe
  0.89  NFRs
  0.99  Iterations
  0.97  Feature 3
  0.99  Feature4
  0.99  Iterations
  0.94  ©2011 Leffingwell, LLC.
⚠ 0.24  ee reer
⚠ 0.27  eee err
  0.98  Features fit
  0.96  in releases
⚠ 0.20  ceeee
⚠ 0.11  A
  0.94  Stories fit in
  1.00  iterations
  0.97  (Implemented by)
  1.00  Tasks
⚠ 0.22  wee
  0.96  Spikes are
  1.00  research,
  1.00  design,
  1.00  refactor
  1.00  Stories
  0.94  See Agile SoftwareRequirements:Lean Requirements Practicesfor Teams,Programs,and the Enterprise andwww.scalingsoftwareagility.wordpress.com
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
ScaledAgile Framework BigPicture
Leffingwell, LLC.
Investment
Themes
Berre
Kanban
Portfolio
Vision
Epic1
Epic2
Epics span
releases
rie
Architectural
Epic3
Architecture
Portfolio
Kanban
Runway
Epic4
continuously
evolves
Managers
Roadmap
©2011 Leffingwell, LLC.
Vision
Release Planning
Systems,applications, products
Releasethemeandobjectives
System Team
Managers
Product
Boreer seeee
rearree
Feature 1
Arch 1
ee ree eer
eee errr
Feature 3
ee reer
eee err
Features fit
in releases
ceeee
Feature 2
Feature4
Release Mgt Team
NFRS
Nonfunctional
requirements
NFRs
Featuresandcomponents
Owner
Scrum/Agile
Product
oeer see
Stories
Stories fit in
iterations
Master
eeie
i
H
(Implemented by)
NFRS
Tasks
Agile Teams
wee
(5-10 typical)
Stories
arereae
Spikes are
research,
ueld
coe
A
refactor
design,
Developers
NFRs
Stories
&Testers
Iterations
Iterations
See Agile SoftwareRequirements:Lean Requirements Practicesfor Teams,Programs,and the Enterprise andwww.scalingsoftwareagility.wordpress.com
```
</details>

<a id="p21"></a>
## 21. 10892_009（ligature）

標籤：ligature, split, cjk；片段 10892_007-011；720×405；欄數判定 two_column=False

<img src="../../images/final_images/10892_009.jpg" width="640">

連字修復：`Be tter` → `Better`

一般斷字修復：`Decis ions` → `Decisions`、`Inform ation` → `Information`

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.97  NHCD Will Continuously Improve With New Data
⚠ 0.41  十
  1.00  NAHBBLUEPRINT
  0.96  Better
  0.93  In ves tm en t
  0.98  Decisions
  0.94  Better
  0.99  Appraise
  0.96  New Homes
  1.00  Better
  0.94  New Home
  0.99  Information
  0.90  Better Data
  0.94  With NHCD
  0.94  Datab as e
  0.98  Better
  0.99  Manage
  0.96  Bus in ess
  1.00  10
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
NHCD Will Continuously Improve With New Data
NAHBBLUEPRINT
Better
In ves tm en t
Decis ions
Better
Better
Appraise
New Home
New Homes
Inform ation
Better
Manage
Bus in ess
Be tter Data
With NHCD
Datab as e
10
十
```
</details>

<a id="p22"></a>
## 22. 5762_043（ligature）

標籤：two_column, ligature, split；片段 5762_031-044；960×540；欄數判定 two_column=True

<img src="../../images/final_images/5762_043.jpg" width="640">

連字修復：`cu stomer` → `customer`

一般斷字修復：`se amless` → `seamless`、`exp erience` → `experience`、`exp ectations` → `expectations`

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.99  How to get there
  0.97  Synergy between online and
  0.95  offline
  0.98  Offer to your customer seamless
  0.96  experience
  0.96  Offer them a range of service
  0.96  matching their expectation and
  0.98  their device expectations
  0.97  Make your digital brand
  0.96  recognizable to facilitante
  1.00  adherence
  1.00  meet-magento.nl
  1.00  Meet
  0.88  27 &28 mel 2015
  0.94  Magento
  1.00  Smile
  0.93  OPEN SOURCE SOLUTIONS
  1.00  #MM15NL
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
How to get there
Synergy between online and
Offer to your cu stomer se amless
offline
exp erience
Offer them a range of service
Make your digital brand
matching their expectation and
recognizable to facilitante
their device exp ectations
adherence
meet-magento.nl
Meet
Magento
Smile
#MM15NL
27 &28 mel 2015
OPEN SOURCE SOLUTIONS
```
</details>

<a id="p23"></a>
## 23. 19708_007（ligature）

標籤：ligature；片段 19708_000-010；720×540；欄數判定 two_column=False

<img src="../../images/final_images/19708_007.jpg" width="640">

連字修復：`Au stralia` → `Australia`

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.97  Global picture Occ
  0.91  Occupancy %,July 2014 YTD
  0.99  STR
  0.99  GLOBAL
  1.00  80
  1.00  75
  1.00  70
  1.00  65
  1.00  60
  0.92  +3.4%
  0.99  -1.6%
  1.00  55
  1.00  50
  1.00  45
⚠ 0.47  ...
  1.00  40
⚠ 0.47  ......
  1.00  35
  1.00  30
  0.97  North America
  0.99  Central&
  0.98  South America
  1.00  1.9%
  1.00  +2.3%
  1.00  +0.7%
  1.00  -1.9%
⚠ 0.49  ............
⚠ 0.58  ...
⚠ 0.45  ...
⚠ 0.57  ......
  1.00  Europe
  0.96  MiddleEast
  1.00  Africa
  1.00  Asia
  1.00  +2.4%
⚠ 0.45  .........
⚠ 0.44  ...
  0.94  Australia &
  0.99  Ocean ia
  0.98  15&16
  0.94  JW Marriot
  0.95  September 2014
  0.98  Quito-Ecuador
  0.99  SAHIC
  0.97  SOUTH AMERICAN
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Global picture Occ
STR
Occupancy %,July 2014 YTD
GLOBAL
80
+2.4%
75
+2.3%
70
1.9%
………
+3.4%
+0.7%
65
-1.6%
60
-1.9%
55
50
……
45
…
…
40
…………
35
…
……
…
30
North America
Central&
Europe
MiddleEast
Africa
Asia
Au stralia &
South America
Ocean ia
15&16
JW Marriot
SAHIC
September 2014
Quito-Ecuador
SOUTH AMERICAN
```
</details>

<a id="p24"></a>
## 24. 20893_030（ligature）

標籤：ligature, split；片段 20893_028-030；720×540；欄數判定 two_column=False

<img src="../../images/final_images/20893_030.jpg" width="640">

連字修復：`under stand` → `understand`

一般斷字修復：`Ma terials` → `Materials`、`sus tainable` → `sustainable`、`transpor tation` → `transportation`、`envir onmental` → `environmental`、`impr ove` → `improve`、`envir onmental` → `environmental`

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.96  SUPPLY CHAIN
  0.96  Raw Materials
  0.89  Agricultural raw
  0.93  materials such
  0.85  as cocoa are
  0.95  sourced from
  0.97  suppliers into
  0.97  safe and value
  0.96  added food
  0.94  products for
  0.93  corsumers
  1.00  High
  0.94  environmental
  0.98  standards have
  0.97  to be met by
  0.99  suppliers and
  0.89  coooa farmers.
  0.99  Manufacturing
  0.99  Pack aging
  0.97  Manufacturing
  0.98  encompasses all
  0.95  the processes that
  0.96  are necessary to
  0.96  transform
  0.96  perishable r aw
  0.97  materials into
  0.92  safe, shelf-stable
  0.98  value-added food
  0.94  products for
  0.91  corsumers.
  0.87  Eficent
  0.90  techndlogies and
  0.98  applying best
  0.95  practices are used
  0.93  to improve
  0.95  environmental
  0.97  impacts.
  0.94  Packaqing is
  0.95  essential to
  0.96  reduang food
  0.97  waste by
  0.99  protecting
  0.95  products during
  0.95  transportation
  0.98  and storage.
  0.89  It is also vital
  0.94  for food safety
  0.98  freshness and
  0.98  providing
  0.89  consumers with
  0.97  nutritional
  0.97  information and
  0.99  portion
  0.96  guidance at the
  0.98  point of
  0.99  purchase
  0.99  Transport &
  1.00  Distribution
  1.00  Promoting
  1.00  Sustainable
  0.99  Consumption
  0.89  Products are
  0.96  delivered via a
  0.92  network ofroad.
  0.95  rail and sea to an
  0.99  increasingly
  0.97  urbarised
  0.96  population.
  0.97  On a daily basis,
  1.00  large
  0.96  corsignments are
  0.90  transoorted to
  0.90  oustomers from
  0.97  factories and
  0.98  dstribution
  0.96  centres,delivering
  0.96  the products in
  0.95  highest quality and
  0.93  on time from the
  0.99  factory to the
  0.89  consumer.
  0.95  The desire to
  0.85  create a more
  0.94  sustainable world
  0.99  requires
  0.99  understanding,
  0.97  collaboration and
  0.94  action at many
  0.99  levels by
  0.93  goverrments,
  0.95  companies, brands
  0.96  and consumers.
  0.95  Thisdrive also
  0.97  comes from
  0.97  consumers
  0.94  themselves,who
  0.97  want to understand
  0.98  the environmental
  0.97  impacts of their
  0.96  choices.
  0.93  Was tes &
  0.99  Recovery
  0.94  Waste has
  0.92  consequence
  0.97  s beyond the
  0.93  loss of
  0.98  valuable
  0.98  products.
  0.95  If waste
  0.99  increase,
  0.94  then scar ce
  0.98  resources
  0.96  such as
  0.96  water, energy
  0.94  and land
  0.99  generate
  0.92  additional
  0.95  oosts for
  0.91  treatment.
  0.99  Reverse
  0.98  logistics
  0.93  Source: Neste.com
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
SUPPLY CHAIN
Raw Ma terials
Manufacturing
Pack aging
Transport &
Promoting
Was tes &
Distribution
Sustainable
Recovery
Consumption
Agricultural raw
Manufacturing
 Packaqing is
 Products are
 The desire to
 Waste has
materials such
encompasses all
essential to
delivered via a
create a more
consequence
as cocoa are
the processes that
reduang food
network ofroad.
sus tainable world
s beyond the
suppliers into
safe and value
sourced from
added food
materials into
are necessary to
transform
perishable r aw
waste by
protecting
products during
transpor tation
population.
rail and sea to an
increasingly
urbarised
requires
action at many
understanding,
collaboration and
products.
loss of
valuable
products for
safe, shelf-stable
and storage.
levels by
If waste
corsumers
value-added food
On a daily basis,
goverrments,
increase,
products for
It is also vital
large
companies, brands
then scar ce
High
corsumers.
for food safety
corsignments are
and consumers.
resources
envir onmental
freshness and
transoorted to
such as
standards have
suppliers and
to be met by
Eficent
applying best
techndlogies and
nutritional
providing
consumers with
dstribution
oustomers from
factories and
Thisdrive also
comes from
consumers
water, energy
generate
and land
coooa farmers.
practices are used
information and
centres,delivering
themselves,who
additional
to impr ove
portion
the products in
want to under stand
oosts for
envir onmental
guidance at the
highest quality and
the environmental
treatment.
impacts.
point of
on time from the
impacts of their
Reverse
purchase
consumer.
factory to the
choices.
logistics
Source: Neste.com
```
</details>

<a id="p25"></a>
## 25. 8420_022（ligature）

標籤：ligature；片段 8420_022-027；842×595；欄數判定 two_column=False

<img src="../../images/final_images/8420_022.jpg" width="640">

連字修復：`invest ment` → `investment`、`invest ment` → `investment`

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.89  C$
  1.00  Cost
  1.00  Structure
  0.93  Year 1
  0.96  Year 2
  0.98  Cost in LE
  0.95  Cost in $
  0.98  Cost in LE
  0.93  Cost in $
  0.99  Location
  1.00  Renting
  0.91  7,000 LE/m EGP
  0.99  168,000
  0.97  $
  0.99  24,000
  0.96  $
  0.88  Decoration & offices
  1.00  EGP
  0.99  60,000
  0.97  $
  1.00  8,571
  0.86  $
  0.99  Infrastructure
  1.00  Networks
  1.00  EGP
  1.00  20,000
  0.99  $
  0.99  2,857
  0.96  S
  1.00  Studio
  0.91  for recordir EGP
  0.99  70,000
  0.99  $
  0.99  10,000
  1.00  EGP
  0.99  30,000
  0.99  $
  0.99  4,286
  1.00  Servicers
  1.00  EGP
  0.99  100,000
  0.99  $
  0.98  14,286
  0.98  $
  0.99  Computers
  0.93  6xPC
  1.00  EGP
  0.99  60,000
  0.98  $
  1.00  8,571
  0.99  EGP
  0.99  40,000
  0.98  $
  0.99  5,714
  1.00  Pills
  0.98  one year
  1.00  EGP
  1.00  50,000
  0.99  $
  0.99  7,143
  1.00  EGP
  0.99  70,000
  0.96  $
  0.99  10,000
  0.98  Total Physical
  1.00  EGP
  0.99  528,000
  0.86  $
  0.98  75,429
  1.00  EGP
  1.00  140,000
  0.79  $
  0.99  20,000
  0.93  Salary (total people)
  0.97  Grand Total
  1.00  EGP
  0.94  978,000 $
  0.98  139,714
  1.00  EGP
  1.00  EGP
  0.98  1,506,000
  0.98  215,143
  1.00  EGP
  1.00  936,000
  0.94  $
  0.99  1,076,000
⚠ 0.54  S
  0.97  133,714
  0.98  153,714
  0.91  engage
  0.98  Starting with
  1.00  minimum
  0.97  investment
  0.99  =$250,000
  0.94  Total investment budget
  0.94  fortwo years = $368,857
  0.99  Stretching
  0.95  budget to
  0.98  $400,000
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Year 1
Year 2
Cost in LE
Cost in $
Cost in LE
Cost in $
Cost
C$
Location
Renting
7,000 LE/m  EGP
168,000
$
24,000
$
Structure
Decoration & offices
EGP
60,000
$
8,571
$
Infrastructure
Networks
EGP
20,000
$
2,857
S
Studio
for recordir  EGP
70,000
$
10,000
EGP
30,000
$
4,286
Servicers
EGP
100,000
$
14,286
$
Computers
6xPC
EGP
60,000
$
8,571
EGP
40,000
$
5,714
Pills
one year
EGP
50,000
$
7,143
EGP
70,000
$
10,000
Total Physical
EGP
528,000
$
75,429
EGP
140,000
$
20,000
Salary (total people)
EGP
978,000  $
139,714
EGP
936,000
$
133,714
Grand Total
EGP
1,506,000
215,143
EGP
1,076,000
S
153,714
Starting with
Stretching
minimum
Total invest ment budget
budget to
invest ment
=$250,000
fortwo years  = $368,857
$400,000
engage
```
</details>

<a id="p26"></a>
## 26. 3953_031（ligature）

標籤：ligature, split；片段 3953_027-034；720×405；欄數判定 two_column=False

<img src="../../images/final_images/3953_031.jpg" width="640">

連字修復：`a ctivities` → `activities`

一般斷字修復：`a chieve` → `achieve`

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.99  Close
  0.99  Welcome
  0.96  Workflow
  0.99  Setup
  0.99  1.Positioning
  0.86  2.
  0.99  Payment
  0.95  3.Handoff
  1.00  1
  0.95  Excitement!
  0.76  2.
  1.00  Login
  0.99  3
  0.95  People intros
  0.93  4
  0.99  Contract
  0.95  1.JStracking
  0.97  2.DNS
  0.97  3.Lead
  0.99  tracking
  1.00  4
  0.99  CRM
  0.98  Teamactivities
  0.93  to help achieve
  0.94  Team activities to
  0.95  help achieve
  0.94  Ex:HubSpot software-as-a-service
  1.00  INBOUND
  0.97  Team activities to
  0.97  help achieve
  0.99  First
  0.98  Campaign
  0.83  1.
  0.96  Define go al
  1.00  2
  0.98  Applytools
  0.99  3
  0.96  Get support
  1.00  4
  0.90  See impact
  0.95  Team activities to
  0.95  help achieve
  0.89  ROI
  0.99  #INBOUND15
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Close
Welcome
Workflow
Setup
Campaign
First
ROI
1.JStracking
1.Positioning
3.Handoff
2.
Payment
1
2.
3
4
Login
People intros
Excitement!
Contract
3.Lead
2.DNS
tracking
1.
2
3
4
See impact
Define go al
Applytools
Get support
4
CRM
Teamactivities
Team a ctivities to
Team activities to
Team activities to
to help a chieve
help achieve
help achieve
help achieve
Ex:HubSpot software-as-a-service
INBOUND
#INBOUND15
```
</details>

<a id="p27"></a>
## 27. 24540_003（ligature）

標籤：ligature, split；片段 24540_001-004；720×540；欄數判定 two_column=False

<img src="../../images/final_images/24540_003.jpg" width="640">

連字修復：`sect or` → `sector`、`sect or` → `sector`、`sect or` → `sector`

一般斷字修復：`In dia` → `India`、`valu ed` → `valued`、`an d` → `and`、`In creased` → `Increased`、`beh ind` → `behind`、`inn ovative` → `innovative`、`preferen ce` → `preference`、`inten se` → `intense`、`th is` → `this`

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.99  Indian stationery market is poised to grow steadily in the
  1.00  future
  0.96  Market Overview
  0.89  •Stationery market in India is valued at INR - bn and
  0.93  has been growing strongly post liberalisation
  0.90  •Increased allocation of funds for sector x1 has been a
  0.94  majorforce behind growth of stationery sector
  0.96  •It is dynamic in nature and creates innovative
  0.94  products and ideas to capture consumer preference
  0.89  •There is intense competition in this sector with new
  0.96  players seeking entry in the market
  0.95  Segment Share by Usage (2010)
  0.95  Market Size & Growth
  0.94  INR bn
  0.73  150i:)
  1.00  100
  1.00  P
  0.99  Q
  1.00  50
  1.00  R
  1.00  0
  0.95  20-
  0.99  20-
  0.95  20--
  0.96  Market Share by Segments (2010)
  1.00  t%
  0.95  Soure:
  0.82  s%
  0.96  Usage 1
  0.95  Usage 2
  0.79  c%
  1.00  b%
  0.87  SATONERYMARKETININDIA2O1PPT
  1.00  a%
  0.98  Segment 1
  0.96  Segment 2
  0.96  Segment 3
  1.00  4
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Indian stationery market is poised to grow steadily in the
future
Market Overview
Market Size & Growth
•Stationery market in  In dia is valu ed at INR - bn an d
INR bn
has been growing strongly post liberalisation
150i:)
•In creased allocation of funds for sect or x1 has been a
R
Q
majorforce beh ind growth of stationery sect or
100
P
•It is dynamic in nature and creates inn ovative
products and ideas to capture consumer preferen ce
50
•There is inten se competition in th is sect or with new
players seeking entry in the market
0
20-
20-
20--
Segment Share by Usage (2010)
Market Share by Segments (2010)
Usage 1
Segment 1
t%
Usage 2
c%
a%
Segment 2
Segment 3
s%
b%
Soure:
SATONERYMARKETININDIA2O1PPT
4
```
</details>

<a id="p28"></a>
## 28. 3496_001（ligature）

標籤：ligature, split；片段 3496_001-007；720×540；欄數判定 two_column=False

<img src="../../images/final_images/3496_001.jpg" width="640">

連字修復：`sect or` → `sector`

一般斷字修復：`sh ift` → `shift`、`inv olves` → `involves`、`ap plications` → `applications`、`Secur ity` → `Security`、`transactio nal` → `transactional`、`Governm ent` → `Government`、`inv olvement` → `involvement`、`in itiatives` → `initiatives`、`an alyzing` → `analyzing`

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.99  Executive Summary
  1.00  Market
  1.00  Drivers&
  0.99  Challenges
  0.99  Cloud
  1.00  Outlook
  0.91  ▪Cloud computing is expected to be the next biggest shift in the IT sector; Expected to grow at a%
  0.91  Cloud computing involves three types of services-
  0.94  -Infrastructure-as-a-service: Includes hardware and technology forcomputing and for operating systems
  0.92  -Platform-as-a-service:Provides an independentplatform as aserviceonwhich developerscan build anddeploy
  0.95  customer applications
  0.92  Software-as-a-service:Software,deployed over internet,running behind afirewall on local area network
  0.88  ▪ Drivers
  0.93  ▪Challenges
  0.92  –Increasing IT spending
  0.96  —Security Issues
  0.94  –Micro,Small and Medium Enterprises
  0.94  —Various transactional and service level issues
  0.94  -Government involvement in cloud computing
  0.96  —Broadband connection
  0.94  -Eliminating technology ob solesces risk
  0.91  —Largepool oftalent for cloud
  0.94  Cloud computing can beused for catering to initiatives likethe ehealth care and e-Governance
  0.93  Cloud computingoffersFrsthe capability to create a highlymobile&virtual structure and provides
  0.94  flexibility to scale up/down based on demand
  0.93  ▪ New cloud computing technology will help both rural and urban areas in providing cost effective
  1.00  education
  0.94  In retail, technology can help in analyzing sales data along with real time inventory management
  1.00  Competition
  0.90  SaaS
  1.00  Domestic
  0.93  Company 1
  0.98  Foreign
  0.96  Company 4
  0.89  Paas
  0.92  Company 2
  0.96  Company 5
  0.92  laas
  0.97  Company 3
  0.96  Company 6
  0.87  CLOUD COMPUTINGMARKET ININDIA 2O1OPPT
  1.00  2
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Executive Summary
▪Cloud computing is expected to be the next biggest sh ift in the IT sect or; Expected to grow at a%
Cloud computing inv olves three types of services-
Market
-Infrastructure-as-a-service: Includes hardware and technology forcomputing and for operating systems
-Platform-as-a-service:Provides an independentplatform as aserviceonwhich developerscan build anddeploy
customer ap plications
Software-as-a-service:Software,deployed over internet,running behind afirewall on local area network
▪ Drivers
▪Challenges
–Increasing IT spending
—Secur ity Issues
Drivers&
–Micro,Small and Medium Enterprises
—Various transactio nal and service level issues
Challenges
-Governm ent inv olvement in cloud computing
—Broadband connection
-Eliminating technology ob solesces risk
—Largepool oftalent for cloud
Cloud computing can beused for catering to in itiatives likethe ehealth care and e-Governance
Cloud computingoffersFrsthe capability to create a highlymobile&virtual structure and provides
Cloud
flexibility to scale up/down based on demand
Outlook
▪ New cloud computing technology will help both rural and urban areas in providing cost effective
education
In retail, technology can help in an alyzing sales data along with real time inventory management
SaaS
Paas
laas
Competition
Domestic
Company 1
Company 2
Company 3
Foreign
Company 4
Company 5
Company 6
CLOUD COMPUTINGMARKET ININDIA 2O1OPPT
2
```
</details>

<a id="p29"></a>
## 29. 16199_011（ligature）

標籤：ligature；片段 16199_011-020；792×612；欄數判定 two_column=False

<img src="../../images/final_images/16199_011.jpg" width="640">

連字修復：`Underst anding` → `Understanding`、`Syst em` → `System`、`syst em` → `system`

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.92  Understanding the System
  0.91  Now that there is a understanding of what a
  0.97  system is, it istime to determine what the
  0.96  company calls its system
  0.95  Isit all the servioes of the company acting
  0.97  together to produce the service of the company
  0.95  Isit selected services that make up a system
  0.94  where this system plays a niche in the company's
  0.95  business and st rat egy
  0.94  Copyright © 2009 Buildwave Technologies,
  0.94  Inc. All rightsreserved.
  1.00  12
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Underst anding the Syst em
Now that there is a understanding of what a
system is, it istime to determine what the
company calls its system
Isit all the servioes of the company acting
together to produce the service of the company
Isit selected services that make up a system
where this syst em plays a niche in the company's
business and st rat egy
Copyright © 2009 Buildwave Technologies,
Inc. All rightsreserved.
12
```
</details>

<a id="p30"></a>
## 30. 3887_004（ligature）

標籤：ligature, split；片段 3887_002-006；960×540；欄數判定 two_column=False

<img src="../../images/final_images/3887_004.jpg" width="640">

連字修復：`proje ct` → `project`

一般斷字修復：`buffe r` → `buffer`

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.98  Tips to Maintain Your Projects on Track
  0.94  Kick off your project
  0.99  Prioritize your
  1.00  projects
  0.97  Monitor your projects on a
  0.98  regular basis
  0.99  Calendar
  0.99  131415
  0.97  2728
  0.98  Re solve
  0.99  issues
  0.99  between
  1.00  teams
  0.96  Build buffer
  0.98  in project
  1.00  schedule
  1.00  Manage
  1.00  project
  0.95  change &
  1.00  impact
  0.99  Share
  0.92  learnings &
  0.97  resource btw.
  1.00  projects
  0.96  CHANGE
```
</details>

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Tips to Maintain Your Projects on Track
Kick off your proje ct
Prioritize your
projects
Monitor your projects on a
regular basis
Share
Re solve
learnings &
issues
resource btw.
between
projects
teams
Calendar
Manage
project
131415
change &
CHANGE
2728
Build buffe r
impact
in project
schedule
```
</details>

<a id="p31"></a>
## 31. 17859_053（table）

標籤：table；片段 17859_050-054；720×540；欄數判定 two_column=False

<img src="../../images/final_images/17859_053.jpg" width="640">

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.99  HUAWEI
  0.97  Sales Revenue
  0.99  China
  0.98  Overseas
  0.98  Total
  0.97  CNY Million
  1.00  2010
  1.00  2009
  0.90  YOY (%)
  0.96  64,771
  0.99  120,405
  0.93  59.038
  0.98  9.7%
  0.96  90,021
  1.00  33.8%
  0.92  185,176
  0.93  149,059
  1.00  24.2%
  0.89  TelecomNetworks
  0.88  Global Services
  0.98  Devices
  0.94  Total
  1.00  2010
  0.92  CNY Million
  1.00  2009
  0.90  YOY (%)
  0.97  122,921
  0.92  99.943
  1.00  23.0%
  0.98  31,507
  0.98  24,499
  0.97  28.6%
  0.96  30,748
  0.95  24,617
  1.00  24.9%
  0.98  185,176
  0.98  149,059
  0.99  24.2%
  0.90  CNY Million
  0.99  Revenue
  0.94  Operating profit
  0.96  Operating Margin
  0.96  Net Profit
  1.00  2010
  0.97  185,176
  0.97  29,271
  1.00  15.8%
  0.98  23,757
  1.00  2009
  0.96  149,059
  0.94  21,052
  0.99  14.1%
  0.99  18,274
  0.99  2008
  0.95  125,217
  0.97  16,197
  1.00  12.9%
  0.98  7,848
  1.00  2007
  0.99  93,792
  0.93  9,115
  0.92  9.7%
  0.99  7,558
  1.00  2006
  0.95  66,365
  0.95  4,846
  0.99  7.3%
  0.99  3,999
  0.95  To enrich life through communication
  0.86  ARPU 1
  0.90  Bandwidth 1
  0.86  Cost1
  0.97  Telecom Networks
  0.93  AllHIP Convergence
  0.94  Application Support
  0.95  Responsive
  0.98  Global Services
  0.99  Collaboration
  0.95  Agility
  0.95  Reduction
  0.98  Enhancement
  0.99  Devices
  0.97  Partnership
  0.97  Customization
  0.96  Value
  0.97  ContinuousCustomer-CentricInnovationandWin-WinCooperation
```
</details>

表格格子重建（BM-table-022，5 列 × 4 欄，信心度 ≥ 0.6 的行）：

| c0 | c1 | c2 | c3 |
|---|---|---|---|
|  |  |  | CNY Million |
|  | 2010 | 2009 | YOY (%) |
| China | 64,771 | 59.038 | 9.7% |
| Overseas | 120,405 | 90,021 | 33.8% |
| Total | 185,176 | 149,059 | 24.2% |

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
HUAWEI
CNY Million
2010
2009
2008
2007
2006
Sales Revenue
Revenue
185,176
149,059
125,217
93,792
66,365
CNY Million
Operating profit
29,271
21,052
16,197
9,115
4,846
2010
2009
YOY (%)
China
64,771
59.038
9.7%
Operating Margin
15.8%
14.1%
12.9%
9.7%
7.3%
Overseas
120,405
90,021
33.8%
Net Profit
23,757
18,274
7,848
7,558
3,999
Total
185,176
149,059
24.2%
CNY Million
2010
2009
YOY (%)
To enrich life through communication
TelecomNetworks
122,921
99.943
23.0%
Global Services
31,507
24,499
28.6%
ARPU 1
Bandwidth 1
Cost1
Devices
30,748
24,617
24.9%
Total
185,176
149,059
24.2%
Telecom Networks
Global Services
Devices
AllHIP Convergence
Collaboration
Partnership
Application Support
Agility
Customization
Responsive
Reduction
Value
Enhancement
ContinuousCustomer-CentricInnovationandWin-WinCooperation
```
</details>

<a id="p32"></a>
## 32. 15769_006（table）

標籤：split, table；片段 15769_006-008；720×540；欄數判定 two_column=False

<img src="../../images/final_images/15769_006.jpg" width="640">

一般斷字修復：`Memb ers` → `Members`

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.99  Key People
  0.98  Key Members
  0.99  Name
  0.99  Designation
  0.97  Date of
  0.99  Appointment
  0.96  Age (years)
  0.94  Shareholders of the Company
  0.92  NiDEK
  0.99  Name
  0.96  No. of Shares held
  0.96  Shareholding Pattern
  0.98  Ownership Structure
  0.93  Total Paid-up Capital
  0.87  x%
  0.99  SAMPL
  0.98  Total Number of shareholders
  0.98  y%
  0.89  Source:
  1.00  researchonindia
  0.99  INRA
  1.00  7
```
</details>

表格格子重建（BM-table-056，1 列 × 4 欄，信心度 ≥ 0.6 的行）：

| c0 | c1 | c2 | c3 |
|---|---|---|---|
| Name | Designation | Appointment Date of | Age (years) |

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Key People
NiDEK
Key Memb ers
Shareholders of the Company
Name
Designation
Appointment
Date of
Age (years)
Name
No. of Shares held
Shareholding Pattern
Ownership Structure
Total Paid-up Capital
INRA
x%
SAMPL
Total Number of shareholders
y%
Source:
researchonindia
7
```
</details>

<a id="p33"></a>
## 33. 365_005（table）

標籤：table；片段 365_003-009；720×540；欄數判定 two_column=False

<img src="../../images/final_images/365_005.jpg" width="640">

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.97  Brandon Hall
  0.86  -QROUP
  0.99  Importance of Learning Programs to
  0.98  Business Strategy
  0.95  Overall
  0.98  Program
  0.98  Job Specific Technical Skills
  0.98  Products and Services
  0.98  Regulatory Compliance
  0.99  Leadership Development
  0.99  Company compliance
  0.97  Job-specific soft skills
  1.00  Rank
  1.00  1
  1.00  2
  1.00  3
  1.00  4
  1.00  5
  1.00  6
  0.99  High Consequence
  0.99  Program
  0.97  Regulatory Compliance
  0.97  Job Specific Technical Skills
  0.99  Company compliance
  0.97  Products and Services
  1.00  Leadership Development
  0.96  Job-specific soft skills
  1.00  Rank
  1.00  1
  1.00  2
  1.00  3
  1.00  4
  1.00  5
  1.00  6
  0.86  BHG,Compliance,2014
  1.00  NetDimensions
```
</details>

表格格子重建（BM-table-010，7 列 × 2 欄，信心度 ≥ 0.6 的行）：

| c0 | c1 |
|---|---|
| Program | Rank |
| Job Specific Technical Skills | 1 |
| Products and Services | 2 |
| Regulatory Compliance | 3 |
| Leadership Development | 4 |
| Company compliance | 5 |
| Job-specific soft skills | 6 |

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Brandon Hall
-QROUP
Importance of Learning Programs to
Business Strategy
Overall
High Consequence
Program
Rank
Program
Rank
Job Specific Technical Skills
1
Regulatory Compliance
1
Products and Services
2
Job Specific Technical Skills
2
Regulatory Compliance
3
Company compliance
3
Leadership Development
4
Products and Services
4
Company compliance
5
Leadership Development
5
Job-specific soft skills
6
Job-specific soft skills
6
BHG,Compliance,2014
NetDimensions
```
</details>

<a id="p34"></a>
## 34. 24883_008（table）

標籤：split, table；片段 24883_008-010；720×540；欄數判定 two_column=False

<img src="../../images/final_images/24883_008.jpg" width="640">

一般斷字修復：`Ma rgin` → `Margin`、`Marg in` → `Margin`、`Eq uity` → `Equity`、`Curre nt` → `Current`

<details open><summary>text_norm（閱讀順序）</summary>

```text
  1.00  Ratio Analysis
  0.99  Key Ratios
  0.97  Profit & Loss Statement
  0.90  y-o-y
  0.99  Particulars
  1.00  change
  1.00  2010
  1.00  2009
  0.99  2008
  1.00  Particulars
  0.96  (2010-09)
  0.96  Profitability Ratios
  0.94  Operating Margin
  0.95  Net Margin
  0.93  Profit Before Tax Margin
  0.92  Retum on Equity
  0.94  Retum on Capital Emplyed
  0.90  Retum On Working Capital
  0.96  Retum on Assets
  0.92  Retum on Fixed Assets
  0.95  Cost Ratios
  0.89  Operating costs(% ofSales)
  0.96  Liquidity Ratios
  0.96  Current Rat io
  0.96  Cash Rat io
  0.97  Efficiency Ratios
  0.93  Fixed Asset Tumover
  0.97  Asset Tumover
  0.97  Current Asset Turnover
  0.99  Financial Snapshot
  0.95  Working Capital Tumover
  0.96  Capital Empbyed Tumover
  0.96  Key Ratio Analysis
  0.92  1mproved
  0.94  INR mn
  0.96  Total Income
  0.95  Net Profit/Loss
  1.00  20
  1.00  A
  0.96  •analysis 1
  0.83  SAMTL
  0.97  15
  1.00  10
  0.95  • analysis 2
  1.00  5
  0.97  0
  0.95  B
  0.99  20-
  0.80  source:
  0.98  Note:
  0.99  researchonindia
  0.87  MBDAlchemie
  1.00  2010
  1.00  9
```
</details>

表格格子重建（BM-table-042，22 列 × 5 欄，信心度 ≥ 0.6 的行）：

| c0 | c1 | c2 | c3 | c4 |
|---|---|---|---|---|
|  | y-o-y |  |  |  |
| Particulars | change | 2010 | 2009 | 2008 |
|  | (2010-09) |  |  |  |
| Profitability Ratios |  |  |  |  |
| Operating Margin |  |  |  |  |
| Net Margin |  |  |  |  |
| Profit Before Tax Margin |  |  |  |  |
| Retum on Equity |  |  |  |  |
| Retum on Capital Emplyed |  |  |  |  |
| Retum On Working Capital |  |  |  |  |
| Retum on Assets |  |  |  |  |
| Retum on Fixed Assets |  |  |  |  |
| Cost Ratios |  |  |  |  |
| Operating costs(% ofSales) |  |  |  |  |
| Liquidity Ratios |  |  |  |  |
| Current Rat io |  |  |  |  |
| Cash Rat io |  |  |  |  |
| Efficiency Ratios |  |  |  |  |
| Fixed Asset Tumover |  |  |  |  |
| Asset Tumover |  |  |  |  |
| Current Asset Turnover |  |  |  |  |
| Working Capital Tumover |  |  |  |  |

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
Ratio Analysis
MBDAlchemie
Key Ratios
Profit & Loss Statement
Particulars
change
y-o-y
2010
2009
2008
Particulars
2010
(2010-09)
Profitability Ratios
Operating Margin
Net Ma rgin
Profit Before Tax Marg in
Retum on Eq uity
Retum on Capital Emplyed
Retum On Working Capital
Retum on Assets
Retum on Fixed Assets
Cost Ratios
Operating costs(% ofSales)
Liquidity Ratios
Curre nt Rat io
Cash Rat io
Efficiency Ratios
Fixed Asset Tumover
Asset Tumover
Current Asset Turnover
Financial Snapshot
Working Capital Tumover
Capital Empbyed Tumover
Key Ratio Analysis
1mproved
INR mn
Total Income
Net Profit/Loss
•analysis 1
SAMTL
20
15
A
10
• analysis 2
5
B
0
20-
Note:
source:
researchonindia
9
```
</details>

<a id="p35"></a>
## 35. 21072_007（table）

標籤：split, table；片段 21072_003-020；720×540；欄數判定 two_column=False

<img src="../../images/final_images/21072_007.jpg" width="640">

一般斷字修復：`in teract` → `interact`、`ar ound` → `around`、`per ceptions` → `perceptions`、`org anisation` → `organisation`、`per ceptions` → `perceptions`、`econom ic` → `economic`

<details open><summary>text_norm（閱讀順序）</summary>

```text
  0.87  And..
  1.00  propellernet
  0.89  make life better"
  0.99  Motivations
  0.96  Beh aviours
  0.98  Information goals
  0.97  Current brand
  0.99  experience
  0.94  Experiencewith
  0.98  competition
  0.94  Landscape-cultural
  1.00  trends
  0.94  Landscape-socio-
  0.94  economic
  0.99  Landscape-media
  0.96  experts,commentators
  0.95  Your customers' worlds
  0.96  What motivates your target audiences to interact with brands like yours?
  0.94  What do we know about their specific b ehaviours around products and services like yours, online and
  0.93  offline?
  0.97  What information do people seek around your products and / or services?
  0.93  What are people's perceptions ofyour organisation based on the experiences they have with it?
  0.96  What are people's perceptions ofyour competitors based on the experiences they have with them?
  0.95  What cultural trends are shaping your target audiences' worlds?
  0.98  What economic and social factors are shaping your target audiences worlds?
  0.96  Who are the comm entators, media sites and publications that your target audiences will be reading?
```
</details>

表格格子重建（BM-table-068，15 列 × 2 欄，信心度 ≥ 0.6 的行）：

| c0 | c1 |
|---|---|
|  | Your customers' worlds |
| Motivations | What motivates your target audiences to interact with brands like yours? |
| Beh aviours | What do we know about their specific b ehaviours around products and services like yours, online and |
|  | offline? |
| Information goals | What information do people seek around your products and / or services? |
| Current brand | What are people's perceptions ofyour organisation based on the experiences they have with it? |
| experience |  |
| Experiencewith | What are people's perceptions ofyour competitors based on the experiences they have with them? |
| competition |  |
| Landscape-cultural | What cultural trends are shaping your target audiences' worlds? |
| trends |  |
| Landscape-socio- | What economic and social factors are shaping your target audiences worlds? |
| economic |  |
| Landscape-media | Who are the comm entators, media sites and publications that your target audiences will be reading? |
| experts,commentators |  |

<details><summary>原始 OCR text（未重排、未修復）</summary>

```text
And..
propellernet
make life better"
Your customers' worlds
Motivations
What motivates your target audiences to in teract with brands like yours?
Beh aviours
What do we know about their specific b ehaviours ar ound products and services like yours, online and
offline?
Information goals
What information do people seek around your products and / or services?
Current brand
What are people's per ceptions ofyour org anisation based on the experiences they have with it?
experience
Experiencewith
What are people's per ceptions ofyour competitors based on the experiences they have with them?
competition
Landscape-cultural
What cultural trends are shaping your target audiences' worlds?
trends
Landscape-socio-
What econom ic and social factors are shaping your target audiences worlds?
economic
Landscape-media
Who are the comm entators, media sites and publications that your target audiences will be reading?
experts,commentators
```
</details>
