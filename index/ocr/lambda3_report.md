# λ₃ OCR 覆蓋率（測試集 TypeIR 草稿）

由 `python -m eval.ocr_coverage_report` 產生。IR 是預標註草稿（不是標準答案）。OCR 行取 figure_ocr 中信心度 ≥ 0.6 的行，去掉 3 字元以內數字字母混雜的片段。覆蓋率 = 有對應 IR 文字的 OCR 行 ÷ 計入的 OCR 行；比對用 `match_text`（標籤容許編輯距離 1，數字與日期須完全相符）。

IR 文字（`ir_texts`）收集內容欄位裡所有印在圖上的字串與數字：label、title、condition、center_label、time、value／values、unit、座標軸的 label／low／high、cells 的 text、items、rows、columns、series 的 name、折線的 x／y、文氏圖的集合名稱。不收：id 與 id 參照、schema_version、type、style，以及解析器選的列舉值（shape、kind、layout、value_source、scale、directed、矩陣格子的 row／col）。

**比對規則**（`src/verify/ocr_coverage.py`）：2 個字元以下、不含數字的 OCR 片段不列入分母（規則 3）。計入的行依序檢查：`match`＝與某段 IR 文字 match_text 相符；`composite`＝同一個 IR 元素的多個欄位依序相連拼成（例如 label＋time，不同元素的文字不合併，規則 1）；`fragment`＝某段 IR 文字的一部分，頭尾落在完整的字或數字上、長度 ≥ 4，數字須完全相同（規則 2）。

## 結構圖：λ₃（不排除任何行）

| 類型 | 圖數 | 有可用文字 | λ₃ 中位數 | λ₃ 平均 | 只用 match 的中位數 | 每圖 OCR 行數中位數 |
|---|---:|---:|---:|---:|---:|---:|
| flowchart | 130 | 130 | 0.88 | 0.82 | 0.18 | 13.00 |
| architecture | 110 | 110 | 0.89 | 0.82 | 0.32 | 17.00 |
| hierarchy | 100 | 99 | 0.96 | 0.89 | 0.50 | 11.00 |
| timeline | 90 | 90 | 0.79 | 0.73 | 0.30 | 19.00 |
| cycle | 90 | 87 | 0.85 | 0.78 | 0.18 | 10.00 |
| matrix | 90 | 90 | 0.92 | 0.86 | 0.17 | 15.00 |
| venn | 90 | 88 | 1.00 | 0.91 | 0.29 | 8.50 |
| table | 70 | 70 | 0.95 | 0.89 | 0.71 | 29.00 |
| **結構圖合計** | 770 | 764 | **0.91** | 0.84 | 0.30 | |

## 各規則涵蓋的行數

百分比的分母是計入的行數（已去掉規則 3 排除的短片段；統計圖另去掉刻度）。
如果某條規則占比異常高，或下方抽樣有明顯不該算涵蓋的例子，代表那條規則太寬鬆。

| 類型 | 計入的行 | match | composite（規則 1） | fragment（規則 2） | 未涵蓋 | 規則 3 排除的短片段 |
|---|---:|---:|---:|---:|---:|---:|
| flowchart | 2337 | 436 (18.7%) | 0 (0.0%) | 1364 (58.4%) | 537 (23.0%) | 55 |
| architecture | 2239 | 750 (33.5%) | 0 (0.0%) | 1020 (45.6%) | 469 (20.9%) | 31 |
| hierarchy | 1420 | 563 (39.6%) | 0 (0.0%) | 645 (45.4%) | 212 (14.9%) | 33 |
| timeline | 2348 | 592 (25.2%) | 9 (0.4%) | 904 (38.5%) | 843 (35.9%) | 47 |
| cycle | 1064 | 236 (22.2%) | 0 (0.0%) | 549 (51.6%) | 279 (26.2%) | 29 |
| matrix | 1571 | 297 (18.9%) | 0 (0.0%) | 970 (61.7%) | 304 (19.4%) | 74 |
| venn | 858 | 289 (33.7%) | 0 (0.0%) | 470 (54.8%) | 99 (11.5%) | 16 |
| table | 2640 | 1598 (60.5%) | 22 (0.8%) | 698 (26.4%) | 322 (12.2%) | 51 |
| bar_chart | 1258 | 816 (64.9%) | 0 (0.0%) | 133 (10.6%) | 309 (24.6%) | 16 |
| line_chart | 640 | 383 (59.8%) | 0 (0.0%) | 31 (4.8%) | 226 (35.3%) | 10 |
| pie_chart | 402 | 292 (72.6%) | 1 (0.2%) | 53 (13.2%) | 56 (13.9%) | 10 |
| **結構圖合計** | 14477 | 4761 (32.9%) | 31 (0.2%) | 6620 (45.7%) | 3065 (21.2%) | 336 |

規則 2 的 6837 行中，4057 行（59.3%）只有一個字。這類最可能是巧合（同一個字出現在別的元素裡），抽查規則 2 時請優先看這些。常見的單字片段：`Management` 57、`Customer` 32、`Data` 26、`Product` 23、`Service` 23、`Business` 20、`Strategy` 18、`Social` 16、`Planning` 14、`System` 14、`Order` 13、`Digital` 13。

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

規則 2 fragment 的隨機抽樣（15 / 6837 行）：

- `BM-hierarchy-012`：OCR `BUSINESS(PROFIT)` ← IR `BUSINESS (PROFIT) MODEL Captures Value`
- `BM-flowchart-121`：OCR `review` ← IR `4. Review and adjust forecasts`
- `BM-matrix-038`：OCR `Bureaucracy` ← IR `Unmature Bureaucracy`
- `BM-architecture-092`：OCR `Based System` ← IR `Therefore Cloud Based System`
- `BM-matrix-069`：OCR `Banking` ← IR `Investment Banking`
- `BM-flowchart-111`：OCR `Collect` ← IR `Collect 4`
- `BM-flowchart-002`：OCR `Overrides` ← IR `Consolidation, Review, Overrides`
- `BM-hierarchy-058`：OCR `Delivers Value` ← IR `VALUE PROPOSITION (Revenue Streams: Delight) Delivers Value`
- `BM-hierarchy-023`：OCR `Local` ← IR `Local Portals`
- `BM-matrix-071`：OCR `Comment` ← IR `COLLABORATE Help Greet Like Comment Share Join Gift Trade Exchange`
- `BM-flowchart-041`：OCR `Planning` ← IR `Planning Procurement Planning Determining what to procure and when`
- `BM-architecture-038`：OCR `Articlemaster data` ← IR `?`
- `BM-flowchart-082`：OCR `expend in buying product?` ← IR `Cost (Pain) At what price will customer buy product/service/tool? What will customer expend in buying product? What is customer acqu. cost? What is annual total cost?`
- `BM-timeline-059`：OCR `Develop a` ← IR `Upside: Capacity increase w/o capital Convert fixed costs to variable Develop a 2nd source Downside: Follow competition`
- `BM-table-006`：OCR `low cost` ← IR `High performance and quality at low cost Ease of travel Up to date wind conditions Reduced environmental impact`

## 統計圖：覆蓋率（診斷用，不算 λ₃）

| 類型 | 圖數 | 有可用文字 | 覆蓋率中位數（排除刻度） | 平均 | 不排除刻度的中位數 | 有刻度被排除的圖 | 排除的行 |
|---|---:|---:|---:|---:|---:|---:|---:|
| bar_chart | 90 | 88 | 0.89 | 0.77 | 0.69 | 57 | 450 |
| line_chart | 70 | 66 | 0.67 | 0.65 | 0.67 | 49 | 375 |
| pie_chart | 70 | 70 | 1.00 | 0.82 | 1.00 | 5 | 18 |

## 刻度規則（決定紀錄）

- **規則**：座標軸刻度是只含數字（canon_number 可解析，例如 0、20%、$5k、1990）、沿同一軸排列（同一列，或左緣／中心／右緣在半個行高內對齊）、間距相等（每段間距與中位數相差 ≤ 20%）、連續至少 3 個的行。
- **只用在統計圖**（bar_chart、line_chart、pie_chart），而且只用在診斷用的覆蓋率。
- **結構圖不套用**：7 種結構圖和表格都在 `tick_exempt_types` 裡，λ₃ 不排除任何行。原因：試算時這條規則在結構圖上排除的多半是內容，例如時間軸的年份（18 張圖 148 行）、表格的數字欄（31 張圖 614 行）、流程圖的步驟編號。

## timeline：覆蓋率最低的 10 張

「OCR 有、IR 沒有」是計入分母但三條規則都沒有涵蓋的 OCR 行。請判斷是 IR 漏記（草稿要在 S06 補上）還是 OCR 雜訊（行內容讀錯、裝飾文字、圖外的字被框進來）。判定記在 `annotations/lambda3_judgments.csv`，重新產生報告時會填進「判定」欄。

| # | 圖 | 覆蓋率 | 已涵蓋／OCR 行 | OCR 有、IR 沒有 | IR 文字 | 判定 |
|---:|---|---:|---:|---|---|---|
| 1 | [BM-timeline-052](../../crops/business_management/timeline/8596_007_r0.png) | 0.10 | 21/206 | `systems.`<br>`if a back`<br>`room tool`<br>`Mobie`<br>`workforce`<br>`analytics`<br>`Data`<br>`mining/Big`<br>`Dala toos`<br>`Corverged`<br>`infrestruclure`<br>`Grid`<br>`computing`<br>`manogement`<br>`Knowiedge`<br>`tools`<br>`Opon source`<br>`development`<br>`Gamification`<br>`Prediclive`<br>`cnalytics`<br>`media/`<br>`social nets`<br>`everywhere`<br>`Real-fime`<br>`multi-porty`<br>`edliting`<br>`Bring your`<br>`own device`<br>`Shared`<br>`databases &`<br>`knowledge`<br>`Dcses`<br>`Legal data`<br>`collection`<br>`tech`<br>`Clouds`<br>`Biometric`<br>`unmanned`<br>`Vrtual data`<br>`centers`<br>`Remote`<br>`presence/`<br>`telepresence`<br>`icentfication`<br>`Workfiow`<br>`opfimization`<br>`Drones &`<br>`UAVS`<br>`Drina`<br>`scon&`<br>`Augmented`<br>`reality`<br>`devices`<br>`language`<br>`tronsiartion`<br>`Hoptic.gesture.`<br>`eye-trocking`<br>`interfaces`<br>`instant outo`<br>`RFID techs`<br>`Enterprise`<br>`app stores`<br>`Lifelogaing`<br>`srrort waatches`<br>`/Quantitiod`<br>`Weorobe`<br>`bechnologies/`<br>`Sel`<br>`&.entrepreneurical transformations`<br>`turbulent overiapping change`<br>`intelligent/`<br>`semantic`<br>`Digital`<br>`cumrencies`<br>`decision`<br>`systemns`<br>`Coaoo`<br>`Intornot of`<br>`Colective`<br>`sO phones`<br>`Lob-on-a`<br>`Personazed`<br>`interactive`<br>`displays`<br>`Everything`<br>`bionket`<br>`lcerues`<br>`chip`<br>`ombedded`<br>`Fabric/`<br>`clothing`<br>`screens`<br>`Audio. video`<br>`reality mining`<br>`Crosh-proof`<br>`code`<br>`cisplarys`<br>`Body`<br>`longuage`<br>`Vartuol`<br>`loarning`<br>`Complex`<br>`Biomatric`<br>`recognition`<br>`retinal`<br>`Machine`<br>`vision &`<br>`processing`<br>`Qenetic`<br>`sensors &ID`<br>`event`<br>`Deep`<br>`Immersive`<br>`phones`<br>`&. lelecoms`<br>`learing`<br>`soffwore`<br>`Sworm`<br>`intelligence`<br>`web`<br>`Telopreserice:`<br>`displays`<br>`robolic`<br>`Hologrophic &`<br>`immersive &`<br>`wolumetrie`<br>`Intelligent`<br>`cssistants`<br>`Colloctive`<br>`inteligence`<br>`tools`<br>`client`<br>`heodsets`<br>`disploys`<br>`control`<br>`Fingernail`<br>`Optical`<br>`computers`<br>`30`<br>`spintronic`<br>`Mind`<br>`microchips`<br>`Toucholole`<br>`Atomicoly`<br>`ombeddod`<br>`hologrophs`<br>`computers`<br>`Skirv-`<br>`screens`<br>`Quantum`<br>`&.crypto.`<br>`preciso`<br>`manufacturing`<br>`Genefic/`<br>`DNA sforoge`<br>`techs`<br>`Self-powered`<br>`Intoligent`<br>`robots`<br>`Biclogical`<br>`computers`<br>`noro devices`<br>`PAS&`<br>`Artificial`<br>`intelligence`<br>`lesteligont`<br>`interfaces`<br>`inteligent`<br>`compufer`<br>`avatars`<br>`Encrypled`<br>`imoges`<br>`Brain`<br>`uplooding`<br>`ICyboro`<br>`mapping &`<br>`lowyers`<br>`memory`<br>`impiants`<br>`Exocortex`<br>`materias &`<br>`devices`<br>`quantum`<br>`prosont` | FIRST HORIZON Current assumptions, paradigms, state of play、NOW、SECOND HORIZON Turbulent overlapping social & entrepreneurial transformations、MEDIUM TERM、THIRD HORIZON POCKETS of the future visible in the present、LONG TERM |  |
| 2 | [BM-timeline-042](../../crops/business_management/timeline/10084_012_r0.png) | 0.15 | 6/39 | `Consulling`<br>`Assess, plan, delne`<br>`Create roadmap.`<br>`Seup VersionOne and`<br>`Full systemn,`<br>`Evaluate perkmance.`<br>`goals and begin`<br>`playock,and`<br>`begin valdaon whh`<br>`portloprogram and`<br>`adap and rewew`<br>`eams and caches`<br>`Edulion`<br>`Foundaion educaton kr`<br>`Setup and`<br>`Foundaion,leader.`<br>`eams,leaders,and`<br>`Admnsvaon ranng.`<br>`and prodc1 oner`<br>`execyhives`<br>`loundaonleaderand`<br>`vanng pius analylics`<br>`and repoing`<br>`Inkegralions`<br>`Sarrllo1ol`<br>`Reine plan and`<br>`Map sysierms.Oeae`<br>`Lhderstand sandard`<br>`negraonsfrougho1`<br>`roadmap fonegratons`<br>`ntegratons Launch`<br>`eratve Launch`<br>`regratons` | Kickoff、Design、Validate、Launch、Continuous Improvement |  |
| 3 | [BM-timeline-032](../../crops/business_management/timeline/9564_010_r0.png) | 0.17 | 28/163 | `1138T`<br>`599`<br>`Hours`<br>`2/19/2014`<br>`2/26/2014`<br>`4/2/2014`<br>`Ride-Alongs Permitted`<br>`770`<br>`171`<br>`55`<br>`50`<br>`42`<br>`82`<br>`94`<br>`78`<br>`78`<br>`78`<br>`55`<br>`105`<br>`147`<br>`229`<br>`323`<br>`401`<br>`479`<br>`557`<br>`Task`<br>`Task Type`<br>`Team`<br>`Est.`<br>`Delta`<br>`Jason S`<br>`32`<br>`32`<br>`Jason S`<br>`24`<br>`2`<br>`2`<br>`2`<br>`2`<br>`2`<br>`2`<br>`2`<br>`Strategy`<br>`Jason S`<br>`8`<br>`Strategy`<br>`4`<br>`Hannah G`<br>`8`<br>`Strategy`<br>`Laura H`<br>`8`<br>`Strategy`<br>`Jason S`<br>`24`<br>`23`<br>`23`<br>`24`<br>`Strategy`<br>`Hannah G`<br>`24`<br>`24`<br>`Research`<br>`Jason S`<br>`12`<br>`12`<br>`Research`<br>`Hannah G`<br>`12`<br>`12`<br>`Research`<br>`Jason S`<br>`16`<br>`-4`<br>`12`<br>`Research`<br>`Hannah G`<br>`16`<br>`12`<br>`4`<br>`Research`<br>`Jason S`<br>`42`<br>`-6`<br>`24`<br>`12`<br>`Research`<br>`Hannah G`<br>`8`<br>`4`<br>`4`<br>`Hannah G`<br>`24`<br>`12`<br>`12`<br>`IXD`<br>`4`<br>`Hannah G`<br>`80`<br>`8`<br>`36`<br>`36`<br>`IXD`<br>`Laura H`<br>`80`<br>`8`<br>`36`<br>`36`<br>`IXD`<br>`Hannah G`<br>`80`<br>`36`<br>`36`<br>`IXD`<br>`Laura H`<br>`80`<br>`36`<br>`36`<br>`IXD`<br>`Hannah G`<br>`24`<br>`VisD`<br>`Laura H`<br>`100`<br>`11`<br>`VisD`<br>`Laura H`<br>`32`<br>`Kurt S`<br>`40`<br>`-4`<br>`4`<br>`4`<br>`4`<br>`4` | Project Name、Project Planning、2/12/2014、Project Lead、2/12/2014、Discovery Workshop、2/12/2014、Discovery Workshop、2/12/2014、Discovery Workshop、2/12/2014、Stakeholder Interviews、2/12/2014、Stakeholder Interviews、2/12/2014、User Interviews、3/5/2014、User Interviews、3/5/2014、Interview Synthesis、3/12/2014、Interview Synthesis、3/12/2014、Strategic Recommendations、3/12/2014、Strategic Recommendations、3/12/2014、Site Architecture、3/5/2014、Wireframe Production Batch 1、3/19/2014、Wireframe Production Batch 1、3/19/2014、Wireframe Production Batch 2、3/26/2014、Wireframe Production Batch 2、3/26/2014、Wireframe Revisions、Visual Design Production、Visual Design revision、Project Management、3/19/2014 | 框選範圍過大：框選範圍包含整張甘特表（任務、人員、工時欄），不只時間軸 |
| 4 | [BM-timeline-022](../../crops/business_management/timeline/6052_015_r0.png) | 0.20 | 2/10 | `Authenticatian in an tlectroni sanking`<br>`Enviranine nt`<br>`Authentkatian in an IntemeT`<br>`Banking eiviran inent`<br>`Authentkatin in an eret`<br>`anking enviran inent`<br>`Suppleinent Ta`<br>`June 2011` | Authentication in an Electronic Banking Environment、August 8, 2001、Authentication in an Internet Banking Environment、October 12, 2005、Supplement to Authentication in an Internet Banking Environment、June 29, 2021 |  |
| 5 | [BM-timeline-006](../../crops/business_management/timeline/14147_011_r0.png) | 0.21 | 10/47 | `SaaS 1.0`<br>`SaaS 2.0`<br>`Wave I: 2001-2006`<br>`Wave Il: 2005-2010`<br>`Wave IIl: 2008-2014`<br>`Cost-effective`<br>`Integrated`<br>`Workflow-enabled`<br>`Software Delivery`<br>`Business Solutions`<br>`Business Transformation`<br>`• Optimized Business Ecosystems`<br>`•IT-targeted Ecosystems`<br>`·Integrated w/ Business Porfolio`<br>`•Inter-enterprise Collaboration`<br>`·Multi-tenancy`<br>`•Limited Configurability`<br>`•Stand-alone Apps`<br>`·Business Marketplaces`<br>`·SaaS Integration Platforms`<br>`Cstomization Capability`<br>`and SaaS ecosystems`<br>`FocusonIntegration`<br>`•IT Utility/SaaS Infrastructure`<br>`• Customized,Personalized Workflow`<br>`• Focus on Business Transformation`<br>`•Focus on TCO/rapid deply`<br>`SaaS`<br>`Tipping-`<br>`Point`<br>`2004`<br>`2007`<br>`2009`<br>`2011`<br>`2012`<br>`2013`<br>`Source:Saugatuck Technology,2007,SaaS Beyond the Tipping Point` | Evolution of Software-as-a-Service、Early Adoption、2003-2006、Mainstream Adoption、2005-2010、Ubiquitous Adoption、2008-2014 |  |
| 6 | [BM-timeline-062](../../crops/business_management/timeline/21342_004_r0.png) | 0.23 | 7/31 | `Identify`<br>`and`<br>`empower`<br>`influential`<br>`activate`<br>`the evolution of the ecosystem`<br>`Develop and implement`<br>`programs`<br>`(meetings,funding,`<br>`initiatives)`<br>`tofoster`<br>`co-Creator networks`<br>`Colab`<br>`ative`<br>`Innov tio`<br>`operinnovtion-`<br>`Network Groor`<br>`Chebrougn 2003`<br>`Serateg`<br>`End-user Innovatior`<br>`Communicate complexity toco-`<br>`create vision`<br>`Measure the transformation of an`<br>`innovation ecosystem` | Economic Innovation (producer innovation) Schumpeter 1934、1934、User Innovation von Hippel 1986、1986、Strategic Innovation Hamel and Prahalad 1994、1994、Open Innovation Chesbrough 2003、2003、Collaborative Innovation Nelson, Rea, Gloor 2005、2005 |  |
| 7 | [BM-timeline-074](../../crops/business_management/timeline/712_003_r0.png) | 0.24 | 7/29 | `AMPEX`<br>`AMD`<br>`(intel)`<br>`Adobe`<br>`EDS`<br>`3Com`<br>`Aol.`<br>`connected`<br>`CISCO`<br>`amazon.com`<br>`facebook`<br>`Google`<br>`OPalantir`<br>`ORACLE`<br>`Litton`<br>`FAIRCHILD`<br>`frontier`<br>`GROUPON`<br>`ADDEPAR`<br>`SAP`<br>`Communicatios`<br>`RelateIO` | electronic tools、semiconductor、enterprise、telecom、consumer、smart enterprise |  |
| 8 | [BM-timeline-011](../../crops/business_management/timeline/193_009_r0.png) | 0.33 | 8/24 | `Digital Work`<br>`Space`<br>`DigitalLeader`<br>`ExpertNetwork`<br>`▪ Open Innovation`<br>`Leanmentality`<br>`New models`<br>`Risk`<br>`Talent`<br>`Employee Branding`<br>`Leadership`<br>`Coaching`<br>`Sucession`<br>`• Designs and`<br>`Roles`<br>`Backoffice` | CONTROL、1、SERVICE、2、DEVELOPMENT、3、INNOVATE、4、SIMPLIFY、5 |  |
| 9 | [BM-timeline-013](../../crops/business_management/timeline/2420_064_r0.png) | 0.33 | 3/9 | `2Year5`<br>`3Monin`<br>`Redesign`<br>`L.5-2Years`<br>`Redesign`<br>`3Month` | Site、Launch new site、Launch new |  |
| 10 | [BM-timeline-025](../../crops/business_management/timeline/1310_055_r0.png) | 0.33 | 3/9 | `(full wrek 40hrs)`<br>`Full Doy Workshops`<br>`[with clinner or evening event]`<br>`Real work ot startups`<br>`(3 coys per week)`<br>`[Deros}` | Programme & Schedule、Basic Knowledge Training [full week 40hrs]、W1、Full Day Workshops [with dinner or evening event]、W2、Full Day Workshops [with dinner or evening event]、W3、Full Day Workshops [with dinner or evening event]、W4、Full Day Workshops [with dinner or evening event]、W5、Full Day Workshops [with dinner or evening event]、W6、Full Day Workshops [with dinner or evening event]、W7、Full Day Workshops [with dinner or evening event]、W8、Full Day Workshops [with dinner or evening event]、W9、Full Day Workshops [with dinner or evening event]、W10、Full Day Workshops [with dinner or evening event]、W11、Full Day Workshops [with dinner or evening event]、W12、Real work at startups (3 days per week)、W2、Real work at startups (3 days per week)、W3、Real work at startups (3 days per week)、W4、Real work at startups (3 days per week)、W5、Real work at startups (3 days per week)、W6、Real work at startups (3 days per week)、W7、Real work at startups (3 days per week)、W8、Real work at startups (3 days per week)、W9、Real work at startups (3 days per week)、W10、Real work at startups (3 days per week)、W11、Real work at startups (3 days per week)、W12、Final Presentation [Demo]、W12 |  |

<details><summary>縮圖</summary>

**BM-timeline-052**（0.10）<br><img src="../../crops/business_management/timeline/8596_007_r0.png" width="420"><br>
**BM-timeline-042**（0.15）<br><img src="../../crops/business_management/timeline/10084_012_r0.png" width="420"><br>
**BM-timeline-032**（0.17）<br><img src="../../crops/business_management/timeline/9564_010_r0.png" width="420"><br>
**BM-timeline-022**（0.20）<br><img src="../../crops/business_management/timeline/6052_015_r0.png" width="420"><br>
**BM-timeline-006**（0.21）<br><img src="../../crops/business_management/timeline/14147_011_r0.png" width="420"><br>
**BM-timeline-062**（0.23）<br><img src="../../crops/business_management/timeline/21342_004_r0.png" width="420"><br>
**BM-timeline-074**（0.24）<br><img src="../../crops/business_management/timeline/712_003_r0.png" width="420"><br>
**BM-timeline-011**（0.33）<br><img src="../../crops/business_management/timeline/193_009_r0.png" width="420"><br>
**BM-timeline-013**（0.33）<br><img src="../../crops/business_management/timeline/2420_064_r0.png" width="420"><br>
**BM-timeline-025**（0.33）<br><img src="../../crops/business_management/timeline/1310_055_r0.png" width="420"><br>

</details>

## venn：覆蓋率最低的 10 張

「OCR 有、IR 沒有」是計入分母但三條規則都沒有涵蓋的 OCR 行。請判斷是 IR 漏記（草稿要在 S06 補上）還是 OCR 雜訊（行內容讀錯、裝飾文字、圖外的字被框進來）。判定記在 `annotations/lambda3_judgments.csv`，重新產生報告時會填進「判定」欄。

| # | 圖 | 覆蓋率 | 已涵蓋／OCR 行 | OCR 有、IR 沒有 | IR 文字 | 判定 |
|---:|---|---:|---:|---|---|---|
| 1 | [BM-venn-008](../../crops/business_management/venn_diagram/23551_032_r0.png) | 0.41 | 7/17 | `application of`<br>`existing knowledge`<br>`Context`<br>`Rework`<br>`Vines et al. 2011`<br>`Pubication`<br>`Knowledge`<br>`Nousalaet al.2010`<br>`Hall, Nousala 2010`<br>`construction cycle` | NOOSPHERE、W1、Individual、Group/team review/extension、Peer review / formalization、NOOSPHERE、W1、Individual、Group/team review/extension、Peer review / formalization |  |
| 2 | [BM-venn-012](../../crops/business_management/venn_diagram/6782_044_r0.png) | 0.50 | 5/10 | `(digital`<br>`entering`<br>`(all functions go`<br>`digital`<br>`too)` | PoS、Online、Hybrid Omnichannel |  |
| 3 | [BM-venn-044](../../crops/business_management/venn_diagram/14949_010_r0.png) | 0.50 | 5/10 | `THE`<br>`MINIMI`<br>`IMIZED`<br>`SUPPI`<br>`WURKING` | MAXIMIZED SERVICE、MINIMIZED SUPPLY COST、MINIMIZED WORKING CAPITAL、THE SWEET SPOT |  |
| 4 | [BM-venn-032](../../crops/business_management/venn_diagram/9668_004_r0.png) | 0.57 | 8/14 | `MEDIA RELATIONS`<br>`BLOODER RELATIONS`<br>`INFLUENCER RELATIONS`<br>`CONTENT`<br>`CREATE FROM EXPERTS`<br>`EMPLOVEESTORIES` | EARNED MEDIA、PAID MEDIA、SHARED MEDIA、OWNED MEDIA |  |
| 5 | [BM-venn-033](../../crops/business_management/venn_diagram/13731_000_r0.png) | 0.57 | 12/21 | `Angmentel`<br>`Inscallatinn`<br>`&Cdit`<br>`Fealurey`<br>`Senie`<br>`Prluct`<br>`Actund`<br>`Prduct`<br>`Cwre` | Augmented Product、Actual Product、Core Product、Installation、Delivery & Credit、After-Sale Service、Warranty、Packaging、Design、Brand Name、Features、Core Benefit、Quality Level |  |
| 6 | [BM-venn-073](../../crops/business_management/venn_diagram/13946_006_r0.png) | 0.60 | 6/10 | `Mlneral`<br>`Key`<br>`Sustalnablllty`<br>`Pollutlon` | Mineral Waste Management、Water Pollution Management、Energy、Key Sustainability Issues、Mineral Waste Management、Water Pollution Management、Energy、Key Sustainability Issues |  |
| 7 | [BM-venn-006](../../crops/business_management/venn_diagram/2171_062_r0.png) | 0.67 | 8/12 | `the`<br>`Gather`<br>`Data`<br>`IMPAC` | Exploring the Vision、Formulating Challenges、Exploring Ideas、Formulating Solutions、Exploring Acceptance、Formulating a Plan、Assessing the Situation、Decide、Decide、Decide、Decide、Decide、Decide、Decide、Decide、Decide |  |
| 8 | [BM-venn-028](../../crops/business_management/venn_diagram/13136_052_r0.png) | 0.67 | 4/6 | `The`<br>`fka` | The Users fka Consumers、Telecom、Content |  |
| 9 | [BM-venn-059](../../crops/business_management/venn_diagram/7301_024_r0.png) | 0.67 | 8/12 | `PrpH&Obi`<br>`Coi &R`<br>`Toam Profic`<br>`Empowemnent` | Hard - Process Factors、Soft - People Factors、Leadership、Roles、Purpose & Objectives、Processes、Productivity、Adaptability、Trust、Communication & Relationships、Team Profile、Morale、Empowerment |  |
| 10 | [BM-venn-066](../../crops/business_management/venn_diagram/6782_076_r1.png) | 0.67 | 10/15 | `the`<br>`the`<br>`the`<br>`The`<br>`Busir` | Digital in the core、Digital in the core、Digital in the core、Digital in the core、The Business、Digital (at the sideline) |  |

<details><summary>縮圖</summary>

**BM-venn-008**（0.41）<br><img src="../../crops/business_management/venn_diagram/23551_032_r0.png" width="420"><br>
**BM-venn-012**（0.50）<br><img src="../../crops/business_management/venn_diagram/6782_044_r0.png" width="420"><br>
**BM-venn-044**（0.50）<br><img src="../../crops/business_management/venn_diagram/14949_010_r0.png" width="420"><br>
**BM-venn-032**（0.57）<br><img src="../../crops/business_management/venn_diagram/9668_004_r0.png" width="420"><br>
**BM-venn-033**（0.57）<br><img src="../../crops/business_management/venn_diagram/13731_000_r0.png" width="420"><br>
**BM-venn-073**（0.60）<br><img src="../../crops/business_management/venn_diagram/13946_006_r0.png" width="420"><br>
**BM-venn-006**（0.67）<br><img src="../../crops/business_management/venn_diagram/2171_062_r0.png" width="420"><br>
**BM-venn-028**（0.67）<br><img src="../../crops/business_management/venn_diagram/13136_052_r0.png" width="420"><br>
**BM-venn-059**（0.67）<br><img src="../../crops/business_management/venn_diagram/7301_024_r0.png" width="420"><br>
**BM-venn-066**（0.67）<br><img src="../../crops/business_management/venn_diagram/6782_076_r1.png" width="420"><br>

</details>
