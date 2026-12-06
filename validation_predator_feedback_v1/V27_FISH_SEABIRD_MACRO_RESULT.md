# V27：5海域における魚の相対的資源量と海鳥の繁殖成績

実行日：2026-12-06 22:39 JST。Cury et al. (2011) の公表観測を用いた、事前固定した記述的再解析。

## 1. 今回得られた結果

**魚を餌とする海鳥の記録を比較した5海域すべてで、資源指標が元の系列平均以上の観測ほど、海鳥の標準化された繁殖成績が高かった。海域を等しく重み付けした平均差は +0.774670、同じ餌記録を共有する観測をまとめた感度集計では +0.786921 だった。** 単位は元の各繁殖系列の標準偏差であり、繁殖率の77.5%増加や雛0.775羽の増加を意味しない。

対象は5海域・17系列・12種の原ラベル・401組の完全対応観測である。各系列の中で「魚の指標が元の平均以上」と「平均未満」の繁殖成績を比べ、系列を海域内で等重み、さらに5海域を等重みにした。北海に177組の観測があっても、全体ではアラスカ湾の29組と同じ1海域分の重みになる。

Cury et al. はすでに、このデータを用いて餌資源と海鳥繁殖の関係を報告している。今回の成果は、魚に限定した海域間の比較、共有する餌記録への重み付け感度、全系列を残した数値表を追加したことにある。元の関係の新発見や、独立した追加観測による追試としては扱わない。[原著](https://doi.org/10.1126/science.1212928)・[著者公開版と補足資料](https://archimer.ifremer.fr/doc/00056/16770/14307.pdf)。

| 海域 | 系列数 | 対応観測数 | 主解析：系列→海域を等重み | 共有餌記録をまとめた感度集計 |
| --- | --- | --- | --- | --- |
| ベンゲラ海流域 | 3 | 54 | +0.271963 | +0.271963 |
| カリフォルニア海流域 | 3 | 72 | +0.853433 | +0.915606 |
| アラスカ湾 | 2 | 29 | +0.437559 | +0.489520 |
| 北海 | 7 | 177 | +1.144777 | +1.113950 |
| ノルウェー海 | 2 | 69 | +1.165615 | +1.143563 |
| 5海域の等重み平均 | 17 | 401 | +0.774670 | +0.786921 |

値が正なら、相対的に餌の多い側で繁殖成績が高い。主解析の海域差は +0.271963 ～ +1.165615 と幅がある。ベンゲラ海流域の Cape Gannet の一系列（ID 3）は **−0.181604** であり、海域平均がすべて正でも、すべての鳥・系列で同じ応答が得られたわけではない。この負の系列も図・表に保持した。

![5海域の比較と全19系列の結果](cury_v27_results/cury_v27_overview.png)

[ベクターPDF](cury_v27_results/cury_v27_overview.pdf)・[SVG](cury_v27_results/cury_v27_overview.svg)・[English figure caption](cury_v27_results/cury_v27_figure_caption.md)。左は魚5海域の主比較、右は負の系列とオキアミ2海域も含む全系列。誤差棒は推定していない。

## 2. 重み付けと海域の選び方を変えたとき

事前に定めた共有餌集計では、同じ餌系列群の中で、元の年と印刷された餌値が完全に一致する記録をまとめた。まず利用可能な鳥の繁殖値を平均し、餌観測群、餌系列群、海域の順に等しく重み付けする。魚の対象では401組が、繁殖値を少なくとも一つ持つ189個の餌観測群に対応した。これは独立標本数189の主張ではない。

この変更後も5海域すべてで差は正だった。主解析の5海域平均について、各海域を一つずつ除くと **+0.676933 ～ +0.900346**、共有餌集計では **+0.697760 ～ +0.915660** となった。これらは残った海域の単純な算術平均であり、交差検証の予測成績や信頼区間ではない。特定の海域を除いた結果を新しい主結果には採用していない。

元データの残る2海域はオキアミに関する記録である。スコシア海は音響調査によるオキアミ量、ニュージーランドは捕獲した成鳥がオキアミを吐き戻す割合を用いた代理指標で、同一の測定法ではない。両者を加えた7海域の参考集計も全て保存した。魚5海域との差を、魚とオキアミの効果差として検定してはいない。

| 範囲 | 重み付け | 海域数 | 平均差 | 正の海域数 | 1海域ずつ除いた平均の範囲 |
| --- | --- | --- | --- | --- | --- |
| fish_primary | equal_series | 5 | +0.774670 | 5/5 | +0.676933 ～ +0.900346 |
| fish_primary | shared_exposure | 5 | +0.786921 | 5/5 | +0.697760 ～ +0.915660 |
| all_context | equal_series | 7 | +0.807918 | 7/7 | +0.748301 ～ +0.897243 |
| all_context | shared_exposure | 7 | +0.816668 | 7/7 | +0.762186 ～ +0.907452 |

スコシア海の系列差は +0.792384、ニュージーランドは +0.989690。両海域とも単一系列のため、二つの重み付けで値は同じになる。

## 3. 生態学的にどこまで言えるか

この資料では、複数の海域にまたがって、相対的な魚資源の多さと高い繁殖成績が併存している。観測数の多い北海を全体の中心に据えなくても、記述的な平均差は正のまま残った。魚を利用する上位捕食者の繁殖を考える際、広域の資源条件を明示する根拠として使える。

一方、海域ごとの値は同じ大きさではなく、ベンゲラの系列間でも符号が異なる。この資料から、全ての海鳥に共通する一律の応答量を置くことはできない。海域、種、元の繁殖指標、観測期間、餌調査の方法が異なり、長期の共変動や交絡を取り除いた推定でもない。

**魚群の形、深さ、潮汐や昼夜が捕食・繁殖に至る経路は、今回の表では測っていない。** この結果を Boids の特定の移動規則、魚群形成による生存利益、鳥による魚の捕食率、漁獲規制の因果効果へ変換するには、対応する観測と別の分析が必要になる。

既存の [pike v25](V25_PIKE_TARGET_CAPTURE_RESULT.md) は捕食者の標的選択と捕獲、[whale v26](V26_WHALE_PREY_FEEDING_RESULT.md) はオキアミを餌とする鯨の潜水内採餌を扱った。今回加わったのは、魚資源と鳥の繁殖が対応する海域間の記述的関係である。局所的なモデルの追加予測利得と、この周辺的な広域の平均差は異なる問いへの答えなので、数値を一つの効果量に足し合わせない。

## 4. 解釈を決める測定と依存性

- **元の平均を境界にする。** 元資料の魚・鳥の値は各系列を標準化した z 値である。欠測を除いた後で平均や標準偏差を計算し直していない。魚の0は元の系列平均を意味し、魚がいない状態ではない。
- **物理量の「最大量の3分の1」は再検証できない。** 公表された数値表には元の物理量、平均、標準偏差がなく、z 値を最大値で割っても元の biomass/max biomass には戻らない。今回の平均以上・未満の比較を、原著の管理閾値の再現と呼ばない。
- **繁殖の単位が異なる。** 元の指標には巣立ちやコロニーからの離脱、初期のパフィン記録で再構成された区分などが含まれる。数値は各系列のSD単位の差であり、共通の雛数、割合、Hedges' g ではない。
- **401組は401の独立した年ではない。** アラスカでは3コロニー×5年の対応が含まれるが、数値表にはコロニーIDがない。年ラベルを修正したり、行順からコロニーIDを作ったりしていない。スコシア海の二つの2004年記録も別の餌値を持つ元記録として保持した。
- **共有餌集計は依存性を完全には除去しない。** ベンゲラや北海には、別々に標準化された関連する餌履歴が残る。一部の餌観測群では、欠測により応答を平均する鳥の構成が異なる。時系列の自己相関や系列選択も解消していない。
- **回顧的な既存資料の解析である。** 原著の標準化は系列全体を使っており、未来の情報を使わない予測とは異なる。5海域は世界の海域から無作為に選んだ標本でもない。今回の結果について、母集団の信頼区間、有意確率、将来予測、普遍則は主張しない。

## 5. English Results and Discussion

### Results

We reanalyzed the numerical supplement to Cury et al. (2011) using a frozen descriptive comparison of supplied breeding z-scores between records with prey z-scores at or above zero and records below zero. The primary fish panel comprised Benguela current, California current, Gulf of Alaska, North Sea and Norwegian Sea: 17 source series, 12 original bird-species labels and 401 complete pairs from 448 printed records. Series contrasts were averaged equally within ecosystems and ecosystem contrasts equally across the five fish systems. The protocol and implementation were committed before the first new contrast was computed; the underlying published hypothesis and observations were already known.

The primary equal-ecosystem contrast was **+0.774670 source breeding-series SD units**, with positive ecosystem contrasts in all five systems. Ecosystem values ranged from +0.271963 in Benguela current to +1.165615 in Norwegian Sea. One source series, Cape Gannet ID 3 in Benguela, had a negative contrast (−0.181604); the other Cape Gannet series and the African penguin series in that ecosystem were positive. All source series were retained.

The prespecified sensitivity grouped records sharing the exact original year and printed prey token within fixed prey-series families. Available bird responses were averaged per exposure, followed by equal exposure, family and ecosystem weighting. The fish panel contained 189 exposure groups with observed responses, which are not claimed to be independent replicates. This weighting yielded a mean contrast of **+0.786921**, again positive in all five fish ecosystems. Arithmetic leave-one-ecosystem-out means ranged from +0.676933 to +0.900346 under the primary weighting and from +0.697760 to +0.915660 under the sensitivity. These values summarize the observed compilation; they are neither prediction folds nor confidence intervals.

The separately labelled seven-ecosystem context included 438 complete pairs in 19 series. Adding Scotia Sea krill biomass and the New Zealand bird-derived krill availability proxy produced means of +0.807918 and +0.816668 under the two weightings. No fish-versus-krill effect was inferred from the difference between these overlapping panels. All signed series, family, ecosystem and scope contrasts, memberships and omissions are reported in the saved tables.

### Discussion

The reanalysis quantifies a geographically recurring association between relative fish availability and standardized seabird breeding performance in the selected published compilation. Its positive equal-ecosystem average is preserved when exact repeated prey records receive different weights. The result provides a transparent macro-scale resource–reproduction comparison for this project, while substantial ecosystem and series heterogeneity remains visible.

The source already tested prey–breeding relationships, so these estimates are not an independent replication or discovery of that relationship. They also cannot recover a physical one-third-biomass threshold: the printed data are within-series z-scores without the original physical means and SDs. The contrast unit is a source breeding-series SD, rather than chicks per nest, a percentage change or a standardized causal treatment effect. Equal ecosystem weighting defines the target summary of this compilation; it does not create a representative global sample.

Shared-prey dependence, temporal dependence, heterogeneous response definitions, missing responses and the original selection of series limit inferential generalization. Exact-token grouping addresses a specified weighting question, not all dependence. Full-series source normalization makes this retrospective. No significance test, population interval, fitted response curve, forecast or causal intervention was added. The observations do not identify fish-school configuration, prey-layer accessibility, tidal or diel mechanisms, or the effect of a particular Boids rule. Those processes require measurements at their relevant spatial and temporal scales.

## 6. 全系列の数値

低餌側は元の prey z < 0、高餌側は元の prey z >= 0。繁殖平均と差はいずれも供給された z 値の単位。鳥の綴りは原資料のラベルを保存している。小数点以下6桁に丸めた表示で、完全精度はCSVに残す。

| ID | 海域 | 鳥の原ラベル | 完全対応数 | 低餌側n | 高餌側n | 低餌側の繁殖平均 | 高餌側の繁殖平均 | 差 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Scotia Sea | Gentoo penguin | 21 | 13 | 8 | -0.301861 | +0.490524 | +0.792384 |
| 2 | Benguela current | Cape Gannet | 22 | 15 | 7 | -0.048315 | +0.103533 | +0.151849 |
| 3 | Benguela current | Cape Gannet | 17 | 12 | 5 | +0.053413 | -0.128191 | -0.181604 |
| 4 | Benguela current | African penguin | 15 | 10 | 5 | -0.281882 | +0.563764 | +0.845646 |
| 5 | North Sea | Arctic skua | 30 | 15 | 15 | -0.735332 | +0.735332 | +1.470664 |
| 6 | North Sea | Great skua | 30 | 15 | 15 | -0.392092 | +0.392092 | +0.784185 |
| 7 | North Sea | Arctic tern | 30 | 15 | 15 | -0.598213 | +0.598213 | +1.196427 |
| 8 | North Sea | Kittiwake | 30 | 15 | 15 | -0.770929 | +0.770929 | +1.541859 |
| 9 | North Sea | Fulmar | 20 | 11 | 9 | -0.408340 | +0.499082 | +0.907422 |
| 10 | North Sea | Shag | 20 | 11 | 9 | -0.555744 | +0.679242 | +1.234986 |
| 11 | North Sea | Common murre | 17 | 9 | 8 | -0.413127 | +0.464768 | +0.877895 |
| 12 | New Zealand | Red-billed gull | 16 | 9 | 7 | -0.432990 | +0.556701 | +0.989690 |
| 13 | Gulf of Alaska | Common murre | 14 | 7 | 7 | -0.239362 | +0.239362 | +0.478724 |
| 14 | Gulf of Alaska | Kittiwake | 15 | 8 | 7 | -0.184984 | +0.211411 | +0.396395 |
| 15 | California current | Common murre | 25 | 13 | 12 | -0.430532 | +0.466409 | +0.896941 |
| 16 | California current | Rhinoceros aucklet | 22 | 12 | 10 | -0.281303 | +0.337564 | +0.618867 |
| 17 | California current | Pigeon guillemot | 25 | 13 | 12 | -0.501356 | +0.543135 | +1.044491 |
| 18 | Norwegian Sea | Atlantic puffin | 45 | 34 | 11 | -0.320764 | +1.079313 | +1.400077 |
| 19 | Norwegian Sea | Kittiwake | 24 | 14 | 10 | -0.329809 | +0.601343 | +0.931153 |

## 7. 共有餌系列群の全結果

「使用した共有餌群数」は繁殖値を持つ群の数。繁殖値のない餌観測群も所属表には残り、全体228群中226群、魚191群中189群が差の計算に入る。

| 群 | 元の系列ID | 海域 | 対応数 | 使用した共有餌群数 | 低餌群数 | 高餌群数 | 低餌側の繁殖平均 | 高餌側の繁殖平均 | 差 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| f01 | [1] | Scotia Sea | 21 | 21 | 13 | 8 | -0.301861 | +0.490524 | +0.792384 |
| f02 | [2] | Benguela current | 22 | 22 | 15 | 7 | -0.048315 | +0.103533 | +0.151849 |
| f03 | [3] | Benguela current | 17 | 17 | 12 | 5 | +0.053413 | -0.128191 | -0.181604 |
| f04 | [4] | Benguela current | 15 | 15 | 10 | 5 | -0.281882 | +0.563764 | +0.845646 |
| f05 | [5,6,7,8] | North Sea | 120 | 30 | 15 | 15 | -0.624142 | +0.624142 | +1.248284 |
| f06 | [9,10,11] | North Sea | 57 | 20 | 11 | 9 | -0.403028 | +0.576590 | +0.979617 |
| f07 | [12] | New Zealand | 16 | 16 | 9 | 7 | -0.432990 | +0.556701 | +0.989690 |
| f08 | [13,14] | Gulf of Alaska | 29 | 15 | 8 | 7 | -0.264134 | +0.225386 | +0.489520 |
| f09 | [15,16,17] | California current | 72 | 25 | 13 | 12 | -0.452876 | +0.462730 | +0.915606 |
| f10 | [18,19] | Norwegian Sea | 69 | 45 | 34 | 11 | -0.279346 | +0.864217 | +1.143563 |

## 8. 全24個の海域除外平均

魚の範囲では残る4海域、全体の範囲では残る6海域の平均。どの列も元の固定した海域値から計算し、モデルの再当てはめは行っていない。

| 除いた海域 | 魚5海域・主解析 | 魚5海域・共有餌集計 | 全7海域・主解析 | 全7海域・共有餌集計 |
| --- | --- | --- | --- | --- |
| ベンゲラ海流域 | +0.900346 | +0.915660 | +0.897243 | +0.907452 |
| カリフォルニア海流域 | +0.754979 | +0.754749 | +0.800332 | +0.800179 |
| アラスカ湾 | +0.858947 | +0.861271 | +0.869644 | +0.871193 |
| 北海 | +0.682143 | +0.705163 | +0.751774 | +0.767121 |
| ノルウェー海 | +0.676933 | +0.697760 | +0.748301 | +0.762186 |
| スコシア海 | 対象外 | 対象外 | +0.810506 | +0.820716 |
| ニュージーランド | 対象外 | 対象外 | +0.777622 | +0.787831 |

## 9. 検証と再現

元PDFは1,045,144 bytes、SHA256 `5c1f8840d3538a3034b660da3face5ab697ffb33597e24fef469b81bdaa031f1`。物理ページ46–51の488行を二つのPDF抽出エンジンで照合し、全8フィールドの文字列が一致した。コードは元PDF、規約、採択記録、488行の正規化された文字列表現のハッシュを確認してから計算した。50行の不完全記録も所属表に残した。

実行前に13項目の実装テスト、8項目の独立監査コードの確認、423個の合成データ出力フィールドの独立比較が通過した。2026-12-06 22:39:48 JSTに実データの集計を一度実行し、独立監査は別のPDF抽出法と50桁Decimal演算で **12,745フィールドを確認してPASS**。最大数値差は **2.220446049250313e-16** だった。計算後の閾値変更、モデル選択、系列除外、解析の再実行は行っていない。図は保存した集計値だけを読み、19点すべてとラベルの表示を目視確認した。

| 段階 | ローカル実行履歴 | 同一ツリーの公開コミット |
| --- | --- | --- |
| 解析規約と採択記録 | `0ba25f725dc3525b0d8ab8fb838c421dc9037aa4` | [8f581313](https://github.com/zuizui0223/boids/commit/8f581313c727d154a07799f835d8d584065ab373) |
| レビュー済み実装 | `ad74812b185529677d5dca1c294da449b037a56d` | [6b3b2013](https://github.com/zuizui0223/boids/commit/6b3b201359d692602622058be4feaaf4f3aff0bc) |

公開ミラーのコミットIDは実行時のIDと異なるが、それぞれのgitツリーは一致する。両ミラーのオブジェクトは集計実行前に作成した。元のローカルオブジェクトを持たない環境でも、監査は固定した内容ハッシュを必須とし、利用できない履歴検証は未確認と明示する。今回のローカル監査では内容と規約→実装の祖先関係をともに確認した。

[事前固定規約](CURY_V27_FREEZE.md)・[採択と範囲の説明](V27_SOURCE_ADMISSION_AND_SCOPE.md)・[事前レビュー](cury_v27_prefit_review.json)・[実行記録](cury_v27_results/cury_v27_execution_receipt.json)・[独立監査](cury_v27_results/cury_v27_independent_audit.json)。結果要約のSHA256は `49401a7d8347a8d04a9b36b84f8e822a16739fde1b8883bca67c25abf29f9410`。

再現時は引用した元PDFを入手し、未使用の出力ディレクトリを指定する。既存結果は上書きできない。Python、pdftotextが必要で、独立監査にはPyMuPDF、描画にはMatplotlibとNumPyを用いる。

```bash
python validation_predator_feedback_v1/cury_v27.py --source-pdf /path/to/14307.pdf --out /tmp/cury_v27_reproduction
python validation_predator_feedback_v1/audit_cury_v27_outputs.py --source-pdf /path/to/14307.pdf --results /tmp/cury_v27_reproduction
python validation_predator_feedback_v1/plot_cury_v27.py /tmp/cury_v27_reproduction
```

元PDFと完全な数値表は再配布せず、新しく作ったコード、派生集計値、観測所属、出典とハッシュを保存している。元資料に独立したCCデータライセンスがあるとは確認していない。

## 10. 保存した成果物

| 内容 | ファイル |
| --- | --- |
| 全体要約・設定・全出力ハッシュ | [cury_v27_summary.json](cury_v27_results/cury_v27_summary.json) |
| 全19系列と両群の件数・平均 | [cury_v27_series.csv](cury_v27_results/cury_v27_series.csv) |
| 共有餌系列群 | [cury_v27_families.csv](cury_v27_results/cury_v27_families.csv) |
| 全7海域×2重み付け | [cury_v27_ecosystems.csv](cury_v27_results/cury_v27_ecosystems.csv) |
| 全4範囲・重み付けの要約 | [cury_v27_scopes.csv](cury_v27_results/cury_v27_scopes.csv) |
| 全24個の海域除外平均 | [cury_v27_leave_one_out.csv](cury_v27_results/cury_v27_leave_one_out.csv) |
| 488行の所属・欠測・出典位置 | [cury_v27_membership.csv](cury_v27_results/cury_v27_membership.csv) |
| 228個の餌観測群の所属 | [cury_v27_exposure_groups.csv](cury_v27_results/cury_v27_exposure_groups.csv) |
| 元データの採択確認 | [cury_v27_admission.json](cury_v27_results/cury_v27_admission.json) |

原著：Cury, P. M., et al. (2011). *Global Seabird Response to Forage Fish Depletion—One-Third for the Birds*. Science 334, 1703–1706. [DOI 10.1126/science.1212928](https://doi.org/10.1126/science.1212928)。
