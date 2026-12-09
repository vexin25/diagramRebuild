# λ₃ OCR 覆蓋率（測試集 TypeIR 草稿）

由 `python -m eval.ocr_coverage_report` 產生。IR 是預標註草稿（不是標準答案）。OCR 行取 figure_ocr 中信心度 ≥ 0.6 的行，去掉 3 字元以內數字字母混雜的片段。覆蓋率 = 有對應 IR 文字的 OCR 行 ÷ 計入的 OCR 行；比對用 `match_text`（標籤容許編輯距離 1，數字與日期須完全相符）。

IR 文字（`ir_texts`）收集內容欄位裡所有印在圖上的字串與數字：label、title、condition、center_label、time、value／values、unit、座標軸的 label／low／high、cells 的 text、items、rows、columns、series 的 name、折線的 x／y、文氏圖的集合名稱。不收：id 與 id 參照、schema_version、type、style，以及解析器選的列舉值（shape、kind、layout、value_source、scale、directed、矩陣格子的 row／col）。

**比對規則**（`src/verify/ocr_coverage.py`）：2 個字元以下、不含數字的 OCR 片段不列入分母（規則 3）。計入的行依序檢查：`match`＝與某段 IR 文字 match_text 相符；`composite`＝同一個 IR 元素的多個欄位依序相連拼成（例如 label＋time，不同元素的文字不合併，規則 1）；`fragment`＝拼回完整標籤：幾個 OCR 片段各是同一段 IR 文字中以完整字詞為邊界的一部分（忽略空格，數字須完全相同），在位置上相鄰（同一標籤範圍內上下排列：水平重疊、上下間距 ≤ 1 個行高），合起來涵蓋該 IR 文字至少 80% 的字元且至少兩個字，才一起算已涵蓋；只對上單一個字的不算（規則 2）。

## 結構圖：λ₃（不排除任何行）

| 類型 | 圖數 | 有可用文字 | λ₃ 中位數 | λ₃ 平均 | 只用 match 的中位數 | 每圖 OCR 行數中位數 |
|---|---:|---:|---:|---:|---:|---:|
| flowchart | 130 | 130 | 0.83 | 0.73 | 0.18 | 13.00 |
| architecture | 110 | 110 | 0.81 | 0.76 | 0.32 | 17.00 |
| hierarchy | 100 | 99 | 1.00 | 0.84 | 0.50 | 11.00 |
| timeline | 90 | 90 | 0.71 | 0.66 | 0.30 | 19.00 |
| cycle | 90 | 87 | 0.79 | 0.71 | 0.18 | 10.00 |
| matrix | 90 | 90 | 0.80 | 0.66 | 0.17 | 15.00 |
| venn | 90 | 88 | 1.00 | 0.88 | 0.29 | 8.50 |
| table | 70 | 70 | 0.90 | 0.83 | 0.71 | 29.00 |
| **結構圖合計** | 770 | 764 | **0.86** | 0.76 | 0.30 | |

## 各規則涵蓋的行數

百分比的分母是計入的行數（已去掉規則 3 排除的短片段；統計圖另去掉刻度）。
如果某條規則占比異常高，或下方抽樣有明顯不該算涵蓋的例子，代表那條規則太寬鬆。

| 類型 | 計入的行 | match | composite（規則 1） | fragment（規則 2） | 未涵蓋 | 規則 3 排除的短片段 |
|---|---:|---:|---:|---:|---:|---:|
| flowchart | 2337 | 436 (18.7%) | 0 (0.0%) | 988 (42.3%) | 913 (39.1%) | 55 |
| architecture | 2239 | 750 (33.5%) | 0 (0.0%) | 824 (36.8%) | 665 (29.7%) | 31 |
| hierarchy | 1420 | 563 (39.6%) | 0 (0.0%) | 531 (37.4%) | 326 (23.0%) | 33 |
| timeline | 2348 | 592 (25.2%) | 9 (0.4%) | 704 (30.0%) | 1043 (44.4%) | 47 |
| cycle | 1064 | 236 (22.2%) | 0 (0.0%) | 467 (43.9%) | 361 (33.9%) | 29 |
| matrix | 1571 | 297 (18.9%) | 0 (0.0%) | 564 (35.9%) | 710 (45.2%) | 74 |
| venn | 858 | 289 (33.7%) | 0 (0.0%) | 438 (51.0%) | 131 (15.3%) | 16 |
| table | 2640 | 1598 (60.5%) | 22 (0.8%) | 492 (18.6%) | 528 (20.0%) | 51 |
| bar_chart | 1258 | 816 (64.9%) | 0 (0.0%) | 107 (8.5%) | 335 (26.6%) | 16 |
| line_chart | 640 | 383 (59.8%) | 0 (0.0%) | 23 (3.6%) | 234 (36.6%) | 10 |
| pie_chart | 402 | 292 (72.6%) | 1 (0.2%) | 47 (11.7%) | 62 (15.4%) | 10 |
| **結構圖合計** | 14477 | 4761 (32.9%) | 31 (0.2%) | 5008 (34.6%) | 4677 (32.3%) | 336 |

規則 2 在結構圖拼回了 1953 個標籤，每個標籤由幾行組成：1 行 25 個、2 行 1316 個、3 行 365 個、4 行 129 個、5 行 54 個、6 行 25 個、7 行 15 個、8 行 12 個、9 行 5 個、10 行 4 個、11 行 2 個、12 行 1 個。

規則 1 composite 的隨機抽樣（15 / 32 行）：

- `BM-timeline-069`：OCR `Lead-TimeGap85days!!!` ← IR `Lead-Time Gap + 85 days`
- `BM-timeline-037`：OCR `Hongyanhe-2012; 2013` ← IR `Hongyanhe + 2012; 2013`
- `BM-table-035`：OCR `3.Flexible` ← IR `3. + Flexible`
- `BM-table-049`：OCR `0.4 9214` ← IR `0.4 + 9214`
- `BM-table-049`：OCR `0.14.507` ← IR `0.1 + 4,507`
- `BM-timeline-037`：OCR `QinshanIl phase 1- 2002; 2004` ← IR `Qinshan II phase 1 + 2002; 2004`
- `BM-timeline-037`：OCR `QinshanIl phase 2-2011; 2012` ← IR `Qinshan II phase 2 + 2011; 2012`
- `BM-table-049`：OCR `9.020.251` ← IR `9.0 + 20,251`
- `BM-table-049`：OCR `13.4 4.561` ← IR `13.4 + 4,561`
- `BM-table-049`：OCR `13.2 4.561` ← IR `13.2 + 4,561`
- `BM-table-035`：OCR `5.Online visibility to Charge back listings` ← IR `5. + Online visibility to Charge back listings`
- `BM-timeline-037`：OCR `Ling AoI-2010; 2011` ← IR `Ling Ao II + 2010; 2011`
- `BM-table-049`：OCR `4.274.000` ← IR `4.2 + 74,000`
- `BM-timeline-037`：OCR `Daya Bay - 1994` ← IR `Daya Bay + 1994`
- `BM-pie_chart-013`：OCR `APAL.28%` ← IR `APAI + 28`

規則 2 fragment 的隨機抽樣（15 / 1953 個標籤）：

- `BM-matrix-059`：OCR `VOLCANO SPOT / [TOOLS: / Product/Service-Analogs]` ← IR `VOLCANO SPOT [TOOLS: Product/Service-Analogs]`
- `BM-venn-084`：OCR `Stuck-in- / the-Middl e / Strategy` ← IR `Stuck-in-the-Middle Strategy`
- `BM-timeline-055`：OCR `powerful / chiefdoms` ← IR `powerful chiefdoms`
- `BM-timeline-044`：OCR `Digital / Media` ← IR `Digital Media`
- `BM-hierarchy-039`：OCR `Functional Maturity / Lean Engineering &` ← IR `Lean Engineering & Functional Maturity`
- `BM-timeline-064`：OCR `23 Sep / 30 Sep` ← IR `23 Sep to 30 Sep`
- `BM-flowchart-069`：OCR `Customer / Creation` ← IR `Customer Creation`
- `BM-cycle-014`：OCR `Supplier / Evaluation` ← IR `Supplier Evaluation`
- `BM-hierarchy-025`：OCR `normal / distribution` ← IR `normal distribution`
- `BM-matrix-041`：OCR `Sweet Spot / Model` ← IR `Sweet Spot Model`
- `BM-table-004`：OCR `HOV Services / Limited` ← IR `HOV Services Limited`
- `BM-flowchart-058`：OCR `Step 3 / Non-VA / 24 minutes` ← IR `Step 3 Non-VA 24 minutes`
- `BM-architecture-041`：OCR `Cyan Blueplanet / {device manager}` ← IR `Cyan Blueplanet (device manager)`
- `BM-flowchart-124`：OCR `Welcome / Workflow` ← IR `Welcome Workflow`
- `BM-cycle-084`：OCR `People / Skills` ← IR `People Skills`

## 統計圖：覆蓋率（診斷用，不算 λ₃）

| 類型 | 圖數 | 有可用文字 | 覆蓋率中位數（排除刻度） | 平均 | 不排除刻度的中位數 | 有刻度被排除的圖 | 排除的行 |
|---|---:|---:|---:|---:|---:|---:|---:|
| bar_chart | 90 | 88 | 0.86 | 0.75 | 0.68 | 57 | 450 |
| line_chart | 70 | 66 | 0.65 | 0.63 | 0.67 | 49 | 375 |
| pie_chart | 70 | 70 | 1.00 | 0.81 | 1.00 | 5 | 18 |

## 刻度規則（決定紀錄）

- **規則**：座標軸刻度是只含數字（canon_number 可解析，例如 0、20%、$5k、1990）、沿同一軸排列（同一列，或左緣／中心／右緣在半個行高內對齊）、間距相等（每段間距與中位數相差 ≤ 20%）、連續至少 3 個的行。
- **只用在統計圖**（bar_chart、line_chart、pie_chart），而且只用在診斷用的覆蓋率。
- **結構圖不套用**：7 種結構圖和表格都在 `tick_exempt_types` 裡，λ₃ 不排除任何行。原因：試算時這條規則在結構圖上排除的多半是內容，例如時間軸的年份（18 張圖 148 行）、表格的數字欄（31 張圖 614 行）、流程圖的步驟編號。

## timeline：覆蓋率最低的 10 張

「OCR 有、IR 沒有」是計入分母但三條規則都沒有涵蓋的 OCR 行。請判斷是 IR 漏記（草稿要在 S06 補上）還是 OCR 雜訊（行內容讀錯、裝飾文字、圖外的字被框進來）。判定記在 `annotations/lambda3_judgments.csv`，重新產生報告時會填進「判定」欄。

| # | 圖 | 覆蓋率 | 已涵蓋／OCR 行 | OCR 有、IR 沒有 | IR 文字 | 判定 |
|---:|---|---:|---:|---|---|---|
| 1 | [BM-timeline-006](../../crops/business_management/timeline/14147_011_r0.png) | 0.09 | 4/47 | `SaaS 1.0`<br>`SaaS 2.0`<br>`Wave I: 2001-2006`<br>`Wave Il: 2005-2010`<br>`Wave IIl: 2008-2014`<br>`Cost-effective`<br>`Integrated`<br>`Workflow-enabled`<br>`Software Delivery`<br>`Business Solutions`<br>`Business Transformation`<br>`• Optimized Business Ecosystems`<br>`•IT-targeted Ecosystems`<br>`·Integrated w/ Business Porfolio`<br>`•Inter-enterprise Collaboration`<br>`·Multi-tenancy`<br>`•Limited Configurability`<br>`•Stand-alone Apps`<br>`·Business Marketplaces`<br>`·SaaS Integration Platforms`<br>`Cstomization Capability`<br>`and SaaS ecosystems`<br>`FocusonIntegration`<br>`•IT Utility/SaaS Infrastructure`<br>`• Customized,Personalized Workflow`<br>`• Focus on Business Transformation`<br>`•Focus on TCO/rapid deply`<br>`SaaS`<br>`Tipping-`<br>`Point`<br>`2003`<br>`2004`<br>`2005`<br>`2006`<br>`2007`<br>`2008`<br>`2009`<br>`2010`<br>`2011`<br>`2012`<br>`2013`<br>`2014`<br>`Source:Saugatuck Technology,2007,SaaS Beyond the Tipping Point` | Evolution of Software-as-a-Service、Early Adoption、2003-2006、Mainstream Adoption、2005-2010、Ubiquitous Adoption、2008-2014 |  |
| 2 | [BM-timeline-052](../../crops/business_management/timeline/8596_007_r0.png) | 0.09 | 18/206 | `systems.`<br>`if a back`<br>`room tool`<br>`Mobie`<br>`workforce`<br>`Social`<br>`analytics`<br>`Data`<br>`mining/Big`<br>`Dala toos`<br>`Corverged`<br>`infrestruclure`<br>`Grid`<br>`computing`<br>`manogement`<br>`Knowiedge`<br>`tools`<br>`Opon source`<br>`development`<br>`Gamification`<br>`Prediclive`<br>`cnalytics`<br>`Social`<br>`media/`<br>`social nets`<br>`everywhere`<br>`Real-fime`<br>`multi-porty`<br>`edliting`<br>`Bring your`<br>`own device`<br>`Shared`<br>`databases &`<br>`knowledge`<br>`Dcses`<br>`Legal data`<br>`collection`<br>`tech`<br>`Clouds`<br>`Biometric`<br>`unmanned`<br>`Vrtual data`<br>`centers`<br>`Remote`<br>`presence/`<br>`telepresence`<br>`icentfication`<br>`Workfiow`<br>`opfimization`<br>`Drones &`<br>`UAVS`<br>`Drina`<br>`scon&`<br>`Augmented`<br>`reality`<br>`devices`<br>`language`<br>`tronsiartion`<br>`Hoptic.gesture.`<br>`eye-trocking`<br>`interfaces`<br>`instant outo`<br>`RFID techs`<br>`Enterprise`<br>`app stores`<br>`Lifelogaing`<br>`srrort waatches`<br>`/Quantitiod`<br>`Weorobe`<br>`bechnologies/`<br>`Sel`<br>`&.entrepreneurical transformations`<br>`turbulent overiapping change`<br>`intelligent/`<br>`semantic`<br>`Digital`<br>`cumrencies`<br>`decision`<br>`systemns`<br>`Coaoo`<br>`Intornot of`<br>`Colective`<br>`sO phones`<br>`Lob-on-a`<br>`Personazed`<br>`interactive`<br>`displays`<br>`Everything`<br>`bionket`<br>`lcerues`<br>`chip`<br>`SECOND HORIZON`<br>`ombedded`<br>`Fabric/`<br>`clothing`<br>`screens`<br>`Audio. video`<br>`reality mining`<br>`Crosh-proof`<br>`code`<br>`cisplarys`<br>`Body`<br>`longuage`<br>`Vartuol`<br>`loarning`<br>`Complex`<br>`Biomatric`<br>`recognition`<br>`retinal`<br>`Machine`<br>`vision &`<br>`processing`<br>`Qenetic`<br>`sensors &ID`<br>`event`<br>`Deep`<br>`Immersive`<br>`phones`<br>`&. lelecoms`<br>`learing`<br>`soffwore`<br>`Sworm`<br>`intelligence`<br>`web`<br>`Telopreserice:`<br>`displays`<br>`robolic`<br>`Hologrophic &`<br>`immersive &`<br>`wolumetrie`<br>`Intelligent`<br>`cssistants`<br>`Colloctive`<br>`inteligence`<br>`tools`<br>`client`<br>`heodsets`<br>`disploys`<br>`control`<br>`Fingernail`<br>`Optical`<br>`computers`<br>`30`<br>`spintronic`<br>`Mind`<br>`microchips`<br>`Toucholole`<br>`Atomicoly`<br>`ombeddod`<br>`hologrophs`<br>`computers`<br>`Skirv-`<br>`screens`<br>`Quantum`<br>`&.crypto.`<br>`preciso`<br>`manufacturing`<br>`Genefic/`<br>`DNA sforoge`<br>`techs`<br>`Self-powered`<br>`Intoligent`<br>`robots`<br>`Biclogical`<br>`computers`<br>`noro devices`<br>`PAS&`<br>`Artificial`<br>`intelligence`<br>`lesteligont`<br>`interfaces`<br>`inteligent`<br>`compufer`<br>`avatars`<br>`Encrypled`<br>`imoges`<br>`Brain`<br>`uplooding`<br>`ICyboro`<br>`mapping &`<br>`lowyers`<br>`memory`<br>`impiants`<br>`Exocortex`<br>`materias &`<br>`devices`<br>`quantum`<br>`prosont` | FIRST HORIZON Current assumptions, paradigms, state of play、NOW、SECOND HORIZON Turbulent overlapping social & entrepreneurial transformations、MEDIUM TERM、THIRD HORIZON POCKETS of the future visible in the present、LONG TERM |  |
| 3 | [BM-timeline-047](../../crops/business_management/timeline/11437_013_r0.png) | 0.11 | 4/38 | `DESIRED STATE`<br>`MAXIMIZE`<br>`Continuousl`<br>`OPTIMIZE`<br>`Seale AgeAdoption`<br>`-Maturity Framework`<br>`-Self-DefiningProcs`<br>`INITIATE`<br>`Buildup`<br>`-Tosm/Project`<br>`themes/misaions`<br>`-Infrastructure/Toe`<br>`Well detined`<br>`Maturity`<br>`-Agile Coaching`<br>`ProductivityRamg`<br>`HIGHLYSCALABLE`<br>`Tools`<br>`-Training`<br>`BETTERTHANORIGINAL`<br>`CURRENT STATE`<br>`Procet`<br>`Metrics/`<br>`INSPECT&ADAPT&IMPROVE`<br>`OperationalModel`<br>`Infrastructure`<br>`FOCUSON'ACCELERATORS`<br>`Agreement`<br>`.Trainin`<br>`STRATEGICINTENT`<br>`CURRENT >DESIRED STATE`<br>`IMPLEMENTBASE-LINE`<br>`APPROVEDIMPLEMENTATION·FINE-TUNE`<br>`"BLUEPRINT"` | CURRENT STATE • Operational Model • Agreement  STRATEGIC INTENT CURRENT > DESIRED STATE APPROVED IMPLEMENTATION "BLUE PRINT"、Today、INITIATE • Team/Project Buildup • Agile Coaching • Tools • Processes/Practices • Metrics/Measures • Infrastructure • Training  • IMPLEMENT BASE-LINE FINE-TUNE、1-3 M、OPTIMIZE • Scale Agile Adoption • Maturity Framework • Well defined Themes/missions • Infrastructure/Tools • Productivity Ramp • Training  • INSPECT & ADAPT & IMPROVE • FOCUS ON 'ACCELERATORS'、3-9/12 M、MAXIMIZE DESIRED STATE • Continuously Improving • High Quality Products • Self-Defining Process Maturity • Enterprise Agility  • HIGHLY SCALABLE • BETTER THAN ORIGINAL、9/12-18/24 M |  |
| 4 | [BM-timeline-062](../../crops/business_management/timeline/21342_004_r0.png) | 0.13 | 4/31 | `Identify`<br>`and`<br>`empower`<br>`influential`<br>`activate`<br>`the evolution of the ecosystem`<br>`Develop and implement`<br>`programs`<br>`(meetings,funding,`<br>`initiatives)`<br>`tofoster`<br>`co-Creator networks`<br>`Colab`<br>`ative`<br>`Innov tio`<br>`operinnovtion-`<br>`Network Groor`<br>`Chebrougn 2003`<br>`Serateg`<br>`innovation-Hamel`<br>`and Prahalad1994`<br>`End-user Innovatior`<br>`von Hippel 1986`<br>`Communicate complexity toco-`<br>`create vision`<br>`Measure the transformation of an`<br>`innovation ecosystem` | Economic Innovation (producer innovation) Schumpeter 1934、1934、User Innovation von Hippel 1986、1986、Strategic Innovation Hamel and Prahalad 1994、1994、Open Innovation Chesbrough 2003、2003、Collaborative Innovation Nelson, Rea, Gloor 2005、2005 |  |
| 5 | [BM-timeline-042](../../crops/business_management/timeline/10084_012_r0.png) | 0.15 | 6/39 | `Consulling`<br>`Assess, plan, delne`<br>`Create roadmap.`<br>`Seup VersionOne and`<br>`Full systemn,`<br>`Evaluate perkmance.`<br>`goals and begin`<br>`playock,and`<br>`begin valdaon whh`<br>`portloprogram and`<br>`adap and rewew`<br>`eams and caches`<br>`Edulion`<br>`Foundaion educaton kr`<br>`Setup and`<br>`Foundaion,leader.`<br>`eams,leaders,and`<br>`Admnsvaon ranng.`<br>`and prodc1 oner`<br>`execyhives`<br>`loundaonleaderand`<br>`vanng pius analylics`<br>`and repoing`<br>`Inkegralions`<br>`Sarrllo1ol`<br>`Reine plan and`<br>`Map sysierms.Oeae`<br>`Lhderstand sandard`<br>`negraonsfrougho1`<br>`roadmap fonegratons`<br>`ntegratons Launch`<br>`eratve Launch`<br>`regratons` | Kickoff、Design、Validate、Launch、Continuous Improvement |  |
| 6 | [BM-timeline-032](../../crops/business_management/timeline/9564_010_r0.png) | 0.17 | 28/163 | `1138T`<br>`599`<br>`Hours`<br>`2/19/2014`<br>`2/26/2014`<br>`4/2/2014`<br>`Ride-Alongs Permitted`<br>`770`<br>`171`<br>`55`<br>`50`<br>`42`<br>`82`<br>`94`<br>`78`<br>`78`<br>`78`<br>`55`<br>`105`<br>`147`<br>`229`<br>`323`<br>`401`<br>`479`<br>`557`<br>`Task`<br>`Task Type`<br>`Team`<br>`Est.`<br>`Delta`<br>`Jason S`<br>`32`<br>`32`<br>`Jason S`<br>`24`<br>`2`<br>`2`<br>`2`<br>`2`<br>`2`<br>`2`<br>`2`<br>`Strategy`<br>`Jason S`<br>`8`<br>`Strategy`<br>`4`<br>`Hannah G`<br>`8`<br>`Strategy`<br>`Laura H`<br>`8`<br>`Strategy`<br>`Jason S`<br>`24`<br>`23`<br>`23`<br>`24`<br>`Strategy`<br>`Hannah G`<br>`24`<br>`24`<br>`Research`<br>`Jason S`<br>`12`<br>`12`<br>`Research`<br>`Hannah G`<br>`12`<br>`12`<br>`Research`<br>`Jason S`<br>`16`<br>`-4`<br>`12`<br>`Research`<br>`Hannah G`<br>`16`<br>`12`<br>`4`<br>`Research`<br>`Jason S`<br>`42`<br>`-6`<br>`24`<br>`12`<br>`Research`<br>`Hannah G`<br>`8`<br>`4`<br>`4`<br>`Hannah G`<br>`24`<br>`12`<br>`12`<br>`IXD`<br>`4`<br>`Hannah G`<br>`80`<br>`8`<br>`36`<br>`36`<br>`IXD`<br>`Laura H`<br>`80`<br>`8`<br>`36`<br>`36`<br>`IXD`<br>`Hannah G`<br>`80`<br>`36`<br>`36`<br>`IXD`<br>`Laura H`<br>`80`<br>`36`<br>`36`<br>`IXD`<br>`Hannah G`<br>`24`<br>`VisD`<br>`Laura H`<br>`100`<br>`11`<br>`VisD`<br>`Laura H`<br>`32`<br>`Kurt S`<br>`40`<br>`-4`<br>`4`<br>`4`<br>`4`<br>`4` | Project Name、Project Planning、2/12/2014、Project Lead、2/12/2014、Discovery Workshop、2/12/2014、Discovery Workshop、2/12/2014、Discovery Workshop、2/12/2014、Stakeholder Interviews、2/12/2014、Stakeholder Interviews、2/12/2014、User Interviews、3/5/2014、User Interviews、3/5/2014、Interview Synthesis、3/12/2014、Interview Synthesis、3/12/2014、Strategic Recommendations、3/12/2014、Strategic Recommendations、3/12/2014、Site Architecture、3/5/2014、Wireframe Production Batch 1、3/19/2014、Wireframe Production Batch 1、3/19/2014、Wireframe Production Batch 2、3/26/2014、Wireframe Production Batch 2、3/26/2014、Wireframe Revisions、Visual Design Production、Visual Design revision、Project Management、3/19/2014 | 框選範圍過大：框選範圍包含整張甘特表（任務、人員、工時欄），不只時間軸 |
| 7 | [BM-timeline-059](../../crops/business_management/timeline/17936_012_r0.png) | 0.20 | 8/41 | `Upslde:`<br>`Upslde:`<br>`Upslde:`<br>`Upslde:`<br>`lowercosts`<br>`Capaclty`<br>`Transform`<br>`Increase`<br>`Value Chaln`<br>`Downslde:`<br>`Workforce`<br>`w/o capltal`<br>`Convert`<br>`Deep best-`<br>`of-class`<br>`reductlon?`<br>`fixed costs`<br>`suppller &`<br>`Lose talent`<br>`to varlable`<br>`partner`<br>`In U.S./E.U.`<br>`relatlonshlps`<br>`Develop a`<br>`source`<br>`Downslde:`<br>`Follow`<br>`competltlon`<br>`Enable`<br>`selectlve ln-`<br>`sourcing In`<br>`transformed`<br>`eco-system` | Upside: lower costs Downside: Workforce reduction? Lose talent in U.S./E.U.、1、Upside: Capacity increase w/o capital Convert fixed costs to variable Develop a 2nd source Downside: Follow competition、2、Upside: New skills & talent Refocus US resource on higher value Footprint in new market、3、Upside: Transform Value Chain Deep best-of-class supplier & partner relationships Enable selective in-sourcing in transformed eco-system、4 |  |
| 8 | [BM-timeline-022](../../crops/business_management/timeline/6052_015_r0.png) | 0.20 | 2/10 | `Authenticatian in an tlectroni sanking`<br>`Enviranine nt`<br>`Authentkatian in an IntemeT`<br>`Banking eiviran inent`<br>`Authentkatin in an eret`<br>`anking enviran inent`<br>`Suppleinent Ta`<br>`June 2011` | Authentication in an Electronic Banking Environment、August 8, 2001、Authentication in an Internet Banking Environment、October 12, 2005、Supplement to Authentication in an Internet Banking Environment、June 29, 2021 |  |
| 9 | [BM-timeline-025](../../crops/business_management/timeline/1310_055_r0.png) | 0.22 | 2/9 | `Basic Knowledge Training`<br>`(full wrek 40hrs)`<br>`Full Doy Workshops`<br>`[with clinner or evening event]`<br>`Real work ot startups`<br>`(3 coys per week)`<br>`[Deros}` | Programme & Schedule、Basic Knowledge Training [full week 40hrs]、W1、Full Day Workshops [with dinner or evening event]、W2、Full Day Workshops [with dinner or evening event]、W3、Full Day Workshops [with dinner or evening event]、W4、Full Day Workshops [with dinner or evening event]、W5、Full Day Workshops [with dinner or evening event]、W6、Full Day Workshops [with dinner or evening event]、W7、Full Day Workshops [with dinner or evening event]、W8、Full Day Workshops [with dinner or evening event]、W9、Full Day Workshops [with dinner or evening event]、W10、Full Day Workshops [with dinner or evening event]、W11、Full Day Workshops [with dinner or evening event]、W12、Real work at startups (3 days per week)、W2、Real work at startups (3 days per week)、W3、Real work at startups (3 days per week)、W4、Real work at startups (3 days per week)、W5、Real work at startups (3 days per week)、W6、Real work at startups (3 days per week)、W7、Real work at startups (3 days per week)、W8、Real work at startups (3 days per week)、W9、Real work at startups (3 days per week)、W10、Real work at startups (3 days per week)、W11、Real work at startups (3 days per week)、W12、Final Presentation [Demo]、W12 |  |
| 10 | [BM-timeline-038](../../crops/business_management/timeline/15863_003_r0.png) | 0.24 | 12/50 | `Happiness`<br>`• We can't find ppl`<br>`to pay for virtual`<br>`Strong demand by LDRs`<br>`quotient`<br>`gifts/dates`<br>`•All couples liked free`<br>`• won't work`<br>`version`<br>`·~$13 CLV`<br>`• 24% testers willing`<br>`• Web won't work`<br>`to pay for travel recs`<br>`·Freemium`<br>`•Mobile tests`<br>`Good couples`<br>`don't talk on`<br>`•I-click Microupdates`<br>`Facebook`<br>`over MOBILE`<br>`• We will monetize`<br>`• Mobile apps to`<br>`10-11% web`<br>`We will monetize virtual`<br>`• Army!`<br>`dates, TRAVEL, LEADs`<br>`• I-click`<br>`distance couples`<br>`microupdates`<br>`rate`<br>`conversion`<br>`24.6% web`<br>`conversion rate`<br>`gifts, dates`<br>`might be MVP`<br>`• Prototype?`<br>`•Mobile App`<br>`•Target all Couples` | We will sell a WEB APP to distance couples & companies they work for、Jan 17、Good, couples don't talk on Facebook We will monetize virtual gifts, dates、Jan 24、We can't find ppl to pay for virtual gifts/dates B2B won't work ~$13 CLV I-click Microupdates over MOBILE We will monetize dates, TRAVEL, LEADs Army?、Jan 31、Web won't work 24% testers willing to pay for travel recs Mobile apps to distance couples I-click microupdates might be MVP、Feb 7、10-11% web conversion rate Prototype?、Feb 14、Not learning、Feb 21、24.6% web conversion rate Mobile App Target all Couples、Feb 28、Strong demand by LDRs All couples liked free version Freemium Mobile tests、Mar 5 |  |

<details><summary>縮圖</summary>

**BM-timeline-006**（0.09）<br><img src="../../crops/business_management/timeline/14147_011_r0.png" width="420"><br>
**BM-timeline-052**（0.09）<br><img src="../../crops/business_management/timeline/8596_007_r0.png" width="420"><br>
**BM-timeline-047**（0.11）<br><img src="../../crops/business_management/timeline/11437_013_r0.png" width="420"><br>
**BM-timeline-062**（0.13）<br><img src="../../crops/business_management/timeline/21342_004_r0.png" width="420"><br>
**BM-timeline-042**（0.15）<br><img src="../../crops/business_management/timeline/10084_012_r0.png" width="420"><br>
**BM-timeline-032**（0.17）<br><img src="../../crops/business_management/timeline/9564_010_r0.png" width="420"><br>
**BM-timeline-059**（0.20）<br><img src="../../crops/business_management/timeline/17936_012_r0.png" width="420"><br>
**BM-timeline-022**（0.20）<br><img src="../../crops/business_management/timeline/6052_015_r0.png" width="420"><br>
**BM-timeline-025**（0.22）<br><img src="../../crops/business_management/timeline/1310_055_r0.png" width="420"><br>
**BM-timeline-038**（0.24）<br><img src="../../crops/business_management/timeline/15863_003_r0.png" width="420"><br>

</details>

## venn：覆蓋率最低的 10 張

「OCR 有、IR 沒有」是計入分母但三條規則都沒有涵蓋的 OCR 行。請判斷是 IR 漏記（草稿要在 S06 補上）還是 OCR 雜訊（行內容讀錯、裝飾文字、圖外的字被框進來）。判定記在 `annotations/lambda3_judgments.csv`，重新產生報告時會填進「判定」欄。

| # | 圖 | 覆蓋率 | 已涵蓋／OCR 行 | OCR 有、IR 沒有 | IR 文字 | 判定 |
|---:|---|---:|---:|---|---|---|
| 1 | [BM-venn-058](../../crops/business_management/venn_diagram/20678_014_r0.png) | 0.00 | 0/6 | `Facebook`<br>`LinkedIn`<br>`Social`<br>`Professional`<br>`CloudCity`<br>`Trust` | Facebook is Social、LinkedIn is Professional、CloudCity is Trust、Facebook is Social、LinkedIn is Professional、CloudCity is Trust |  |
| 2 | [BM-venn-073](../../crops/business_management/venn_diagram/13946_006_r0.png) | 0.10 | 1/10 | `Mlneral`<br>`Waste`<br>`Management`<br>`Key`<br>`Sustalnablllty`<br>`Issues`<br>`Water`<br>`Management`<br>`Pollutlon` | Mineral Waste Management、Water Pollution Management、Energy、Key Sustainability Issues、Mineral Waste Management、Water Pollution Management、Energy、Key Sustainability Issues |  |
| 3 | [BM-venn-044](../../crops/business_management/venn_diagram/14949_010_r0.png) | 0.30 | 3/10 | `MAXIMIZED`<br>`MINIMI`<br>`IMIZED`<br>`SUPPI`<br>`WURKING`<br>`COST`<br>`CAPITAL` | MAXIMIZED SERVICE、MINIMIZED SUPPLY COST、MINIMIZED WORKING CAPITAL、THE SWEET SPOT |  |
| 4 | [BM-venn-023](../../crops/business_management/venn_diagram/21761_012_r2.png) | 0.33 | 4/12 | `Phase4`<br>`Design`<br>`Phase5`<br>`Phase3`<br>`Devdopment`<br>`Roadmap&`<br>`Foundation`<br>`Activities` | Phase 1 Design、Phase 3 Readiness & Foundation Activities、Phase 5 Development、Phase 5 Test、Phase 5 Improve |  |
| 5 | [BM-venn-008](../../crops/business_management/venn_diagram/23551_032_r0.png) | 0.41 | 7/17 | `application of`<br>`existing knowledge`<br>`Context`<br>`Rework`<br>`Vines et al. 2011`<br>`Pubication`<br>`Knowledge`<br>`Nousalaet al.2010`<br>`Hall, Nousala 2010`<br>`construction cycle` | NOOSPHERE、W1、Individual、Group/team review/extension、Peer review / formalization、NOOSPHERE、W1、Individual、Group/team review/extension、Peer review / formalization |  |
| 6 | [BM-venn-033](../../crops/business_management/venn_diagram/13731_000_r0.png) | 0.43 | 9/21 | `Angmentel`<br>`Inscallatinn`<br>`Delivery`<br>`&Cdit`<br>`Fealurey`<br>`Senie`<br>`After-`<br>`Sale`<br>`Prluct`<br>`Actund`<br>`Prduct`<br>`Cwre` | Augmented Product、Actual Product、Core Product、Installation、Delivery & Credit、After-Sale Service、Warranty、Packaging、Design、Brand Name、Features、Core Benefit、Quality Level |  |
| 7 | [BM-venn-006](../../crops/business_management/venn_diagram/2171_062_r0.png) | 0.50 | 6/12 | `the`<br>`Formulating`<br>`Gather`<br>`Data`<br>`Ideas`<br>`IMPAC` | Exploring the Vision、Formulating Challenges、Exploring Ideas、Formulating Solutions、Exploring Acceptance、Formulating a Plan、Assessing the Situation、Decide、Decide、Decide、Decide、Decide、Decide、Decide、Decide、Decide |  |
| 8 | [BM-venn-012](../../crops/business_management/venn_diagram/6782_044_r0.png) | 0.50 | 5/10 | `(digital`<br>`entering`<br>`(all functions go`<br>`digital`<br>`too)` | PoS、Online、Hybrid Omnichannel |  |
| 9 | [BM-venn-082](../../crops/business_management/venn_diagram/3921_010_r1.png) | 0.56 | 5/9 | `Gaining Customers`<br>`MQL`<br>`Opportunity`<br>`Prospect` | Prospecting、Lead Scoring、Opportunity Scoring、Pricing、Prospecting、Lead Scoring、Opportunity Scoring、Pricing |  |
| 10 | [BM-venn-032](../../crops/business_management/venn_diagram/9668_004_r0.png) | 0.57 | 8/14 | `MEDIA RELATIONS`<br>`BLOODER RELATIONS`<br>`INFLUENCER RELATIONS`<br>`CONTENT`<br>`CREATE FROM EXPERTS`<br>`EMPLOVEESTORIES` | EARNED MEDIA、PAID MEDIA、SHARED MEDIA、OWNED MEDIA |  |

<details><summary>縮圖</summary>

**BM-venn-058**（0.00）<br><img src="../../crops/business_management/venn_diagram/20678_014_r0.png" width="420"><br>
**BM-venn-073**（0.10）<br><img src="../../crops/business_management/venn_diagram/13946_006_r0.png" width="420"><br>
**BM-venn-044**（0.30）<br><img src="../../crops/business_management/venn_diagram/14949_010_r0.png" width="420"><br>
**BM-venn-023**（0.33）<br><img src="../../crops/business_management/venn_diagram/21761_012_r2.png" width="420"><br>
**BM-venn-008**（0.41）<br><img src="../../crops/business_management/venn_diagram/23551_032_r0.png" width="420"><br>
**BM-venn-033**（0.43）<br><img src="../../crops/business_management/venn_diagram/13731_000_r0.png" width="420"><br>
**BM-venn-006**（0.50）<br><img src="../../crops/business_management/venn_diagram/2171_062_r0.png" width="420"><br>
**BM-venn-012**（0.50）<br><img src="../../crops/business_management/venn_diagram/6782_044_r0.png" width="420"><br>
**BM-venn-082**（0.56）<br><img src="../../crops/business_management/venn_diagram/3921_010_r1.png" width="420"><br>
**BM-venn-032**（0.57）<br><img src="../../crops/business_management/venn_diagram/9668_004_r0.png" width="420"><br>

</details>
