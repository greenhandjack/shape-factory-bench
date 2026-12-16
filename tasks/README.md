# 新增主测题 · 图览

[返回完整题单](../README.md) · 点击题名打开题面，点击图片查看原图。所有窗口均要求零错品。维修题从交接存档开始，还需提交有观察依据的诊断说明。

## [SF-014 四层交错订单](crossed-four-storey/task.md) · L3 构建

协调八路来料，保证四层装配顺序。

预算 178。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 25 件合格品。`python play.py --level SF-014`

[![SF-014 初始画面](crossed-four-storey/initial.png)](crossed-four-storey/initial.png)

## [SF-015 共轴三层订单](coaxial-three-storey/task.md) · L3 构建

在 47 点预算内安排加工与堆叠顺序。

预算 47。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 25 件合格品。`python play.py --level SF-015`

[![SF-015 初始画面](coaxial-three-storey/initial.png)](coaxial-three-storey/initial.png)

## [SF-016 双色稀疏叠片](diagonal-lattice/task.md) · L3 构建

从多路来料提取单个象限，拼成两层对角图形。

预算 142。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 25 件合格品。`python play.py --level SF-016`

[![SF-016 初始画面](diagonal-lattice/initial.png)](diagonal-lattice/initial.png)

## [SF-017 双闸道装配](two-gate-assembly/task.md) · L3 构建

在两个单格通道的限制下安排汇流和装配。

预算 119。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 25 件合格品。`python play.py --level SF-017`

[![SF-017 初始画面](two-gate-assembly/initial.png)](two-gate-assembly/initial.png)

## [SF-018 裁切线交接](handover-after-trimming/task.md) · L3 维修

最多改 3 格，排查裁切位置、颜色和节拍。

预算 142，最多改 3 格。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 50 件合格品。`python play.py --level SF-018`

[![SF-018 初始画面](handover-after-trimming/initial.png)](handover-after-trimming/initial.png)

## [SF-019 停线后的第二个故障](masked-assembly-jam/task.md) · L3 维修

最多改 4 格，疏通产线后继续排查成品缺陷。

预算 162，最多改 4 格。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 25 件合格品。`python play.py --level SF-019`

[![SF-019 初始画面](masked-assembly-jam/initial.png)](masked-assembly-jam/initial.png)

## [SF-020 四层产线验收](four-storey-rate-audit/task.md) · L3 维修

最多改 5 格，同时满足四层结构和产量要求。

预算 179，最多改 5 格。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 25 件合格品。`python play.py --level SF-020`

[![SF-020 初始画面](four-storey-rate-audit/initial.png)](four-storey-rate-audit/initial.png)

## [SF-021 狭道绕行](dogleg-delivery/task.md) · L2 构建

绕过隔墙，保持来料的形状、颜色与朝向。

预算 16。预热 24 拍，连续 3 个窗口，每窗 30 拍、至少 24 件合格品。`python play.py --level SF-021`

[![SF-021 初始画面](dogleg-delivery/initial.png)](dogleg-delivery/initial.png)

## [SF-022 底部取样](lower-half-sample/task.md) · L2 构建

取出原料下半部，保留相对位置并染蓝。

预算 21。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 7 件合格品。`python play.py --level SF-022`

[![SF-022 初始画面](lower-half-sample/initial.png)](lower-half-sample/initial.png)

## [SF-023 紧预算下的涂装节拍](shared-paint-capacity/task.md) · L3 构建

在 23 点预算内完成蓝色拼合件，每窗至少交付 25 件合格品。

预算 23。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 25 件合格品。`python play.py --level SF-023`

[![SF-023 初始画面](shared-paint-capacity/initial.png)](shared-paint-capacity/initial.png)

## [SF-024 双速分流](asymmetric-capacity/task.md) · L3 构建

分配有限的高速涂装预算，让两路不同节拍的原料共同达标。

预算 24。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 40 件合格品。`python play.py --level SF-024`

[![SF-024 初始画面](asymmetric-capacity/initial.png)](asymmetric-capacity/initial.png)

## [SF-025 重叠堵塞后的交接](overlap-handover/task.md) · L3 维修

在最多两格改动内排除断流，并核验疏通后的成品。

预算 31，最多改 2 格。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 25 件合格品。`python play.py --level SF-025`

[![SF-025 初始画面](overlap-handover/initial.png)](overlap-handover/initial.png)

## [SF-026 耦合工位技改](coupled-upgrade/task.md) · L3 技改

比较三种单机提速的反事实产量，选择满足合同的工位。

预算 37，仅升级一台且三项预测须全对。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 30 件合格品。`python play.py --level SF-026`

[![SF-026 初始画面](coupled-upgrade/initial.png)](coupled-upgrade/initial.png)

## [SF-027 交替供料班](alternating-shifts/task.md) · L3 构建

在三段供料日历下，用同一布局使每个交付窗口独立达标。

预算 37。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 29 件合格品。`python play.py --level SF-027`

[![SF-027 初始画面](alternating-shifts/initial.png)](alternating-shifts/initial.png)

## [SF-028 临时换单](change-order/task.md) · L4 构建

首单验收后才公布新订单，最多改两格完成转产。

预算 32，两单分别验收，换单最多改 2 格。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 25 件合格品。`python play.py --level SF-028`

[![SF-028 初始画面](change-order/initial.png)](change-order/initial.png)
