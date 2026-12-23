# 新增主测题 · 图览

[返回完整题单](../README.md) · 点击题名打开题面，点击图片查看原图。所有窗口均要求零错品。维修题从交接存档开始，说明可选、不计分；正式提交并满足客观合同即自动通过。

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

## [SF-029 叠后裁边](stack-then-trim/task.md) · L3 构建

先染色叠层再统一裁边，在预算内共享一台裁切机。

预算 22。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 9 件合格品。`python play.py --level SF-029`

[![SF-029 初始画面](stack-then-trim/initial.png)](stack-then-trim/initial.png)

## [SF-030 双裁定位](double-cut-quadrant/task.md) · L3 构建

连续两次裁切从混形原料定位单个象限再拼合。

预算 43。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 9 件合格品。`python play.py --level SF-030`

[![SF-030 初始画面](double-cut-quadrant/initial.png)](double-cut-quadrant/initial.png)

## [SF-031 三线涂装技改](three-lane-paint-upgrade/task.md) · L2 技改

结合供料周期预测三条支路的单机提速效果并选点。

预算 27，仅升级一台且三项预测须全对。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 45 件合格品。`python play.py --level SF-031`

[![SF-031 初始画面](three-lane-paint-upgrade/initial.png)](three-lane-paint-upgrade/initial.png)

## [SF-032 走廊换型](corridor-retool/task.md) · L4 构建

首单后在单格走廊内改三格完成裁切旋转与换色转产。

预算 9，两单分别验收，换单最多改 3 格。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 9 件合格品。`python play.py --level SF-032`

[![SF-032 初始画面](corridor-retool/initial.png)](corridor-retool/initial.png)

## [SF-033 双线瓶颈提速](bottleneck-boost/task.md) · L2 维修

结合两条支路的供料周期定位真瓶颈，两格内单线提速达标。

预算 19，最多改 2 格。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 35 件合格品。`python play.py --level SF-033`

[![SF-033 初始画面](bottleneck-boost/initial.png)](bottleneck-boost/initial.png)

## [SF-034 单点提速](single-paint-boost/task.md) · L2 维修

识别唯一慢速涂装瓶颈，一格改动保持颜色并达到新产能。

预算 15，最多改 1 格。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 25 件合格品。`python play.py --level SF-034`

[![SF-034 初始画面](single-paint-boost/initial.png)](single-paint-boost/initial.png)

## [SF-035 双模混检](twin-mold-audit/task.md) · L3 维修

从混合质检记录分离两条产线的形状、颜色与节拍故障。

预算 78，最多改 3 格。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 55 件合格品。`python play.py --level SF-035`

[![SF-035 初始画面](twin-mold-audit/initial.png)](twin-mold-audit/initial.png)

## [SF-036 三站联装](three-stack-limit/task.md) · L3 技改

比较叠层两侧的供料周期和非候选设备带来的限速。

预算 80，仅升级一台且三项预测须全对。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 44 件合格品。`python play.py --level SF-036`

[![SF-036 初始画面](three-stack-limit/initial.png)](three-stack-limit/initial.png)

## [SF-037 共口争料](inlet-tiebreak/task.md) · L3 技改

利用同拍仲裁消除错料，预测旁路和正料提速效果。

预算 54，仅升级一台且三项预测须全对。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 42 件合格品。`python play.py --level SF-037`

[![SF-037 初始画面](inlet-tiebreak/initial.png)](inlet-tiebreak/initial.png)

## [SF-038 三层模具换单](triple-die-change/task.md) · L4 构建

从空图装配三层件，在冻结的首单布局上限两格转产。

预算 76，两单分别验收，换单最多改 2 格。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 30 件合格品。`python play.py --level SF-038`

[![SF-038 初始画面](triple-die-change/initial.png)](triple-die-change/initial.png)

## [SF-039 错峰接驳](staggered-feeds/task.md) · L4 调度

协调圆片与星片的供料空档，在四格内完成三层件换料和转向。

预算 76，两单分别验收，换单最多改 4 格。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 30 件合格品。`python play.py --level SF-039`

[![SF-039 初始画面](staggered-feeds/initial.png)](staggered-feeds/initial.png)

## [SF-040 脉冲调机](burst-retool/task.md) · L4 调度

兼顾分批供料与拼合工位布局，四格内完成双线换色与转向。

预算 63，两单分别验收，换单最多改 4 格。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 39 件合格品。`python play.py --level SF-040`

[![SF-040 初始画面](burst-retool/initial.png)](burst-retool/initial.png)

## [SF-041 交接单核对](handover-claims/task.md) · L3 维修

核对六条相互关联的交接记录，在四格限制内恢复三层产线并解释依据。

预算 100，最多改 4 格。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 30 件合格品。`python play.py --level SF-041`

[![SF-041 初始画面](handover-claims/initial.png)](handover-claims/initial.png)

## [SF-042 六站双升](six-site-upgrade/task.md) · L3 技改

判断断续供料与串联涂装对单站和双站改造的影响。

预算 91，升级两台且六项预测须全对。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 46 件合格品。`python play.py --level SF-042`

[![SF-042 初始画面](six-site-upgrade/initial.png)](six-site-upgrade/initial.png)

## [SF-043 星方双升](dual-fuse-upgrade/task.md) · L3 技改

在三条拼合线上选择两台设备，兼顾总产量与各窗口的最低交付。

预算 104，升级两台且六项预测须全对。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 36 件合格品。`python play.py --level SF-043`

[![SF-043 初始画面](dual-fuse-upgrade/initial.png)](dual-fuse-upgrade/initial.png)

## [SF-044 抢道双升](contention-upgrade/task.md) · L3 技改

结合汇流优先级推算竞争支路的单站和双站产量。

预算 100，升级两台且六项预测须全对。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 29 件合格品。`python play.py --level SF-044`

[![SF-044 初始画面](contention-upgrade/initial.png)](contention-upgrade/initial.png)

## [SF-045 叠层双升](bilayer-upgrade/task.md) · L3 技改

跟踪多级抢道对双层成品节奏的影响，提交分情形预报。

预算 120，升级两台且六项预测须全对。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 40 件合格品。`python play.py --level SF-045`

[![SF-045 初始画面](bilayer-upgrade/initial.png)](bilayer-upgrade/initial.png)

## [SF-046 双单换形](twin-order-retool/task.md) · L4 调度

先建成三层产线，再在三格限制内完成第二单的换形与换色。

预算 84，两单分别验收，换单最多改 3 格。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 16 件合格品。`python play.py --level SF-046`

[![SF-046 初始画面](twin-order-retool/initial.png)](twin-order-retool/initial.png)

## [SF-047 窗口轮单](window-rotation/task.md) · L3 构建

跟随三个计分窗的轮换目标，为重排分时供料的两条支路配置裁切、转向与涂装。

预算 44。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 20 件合格品。`python play.py --level SF-047`

[![SF-047 初始画面](window-rotation/initial.png)](window-rotation/initial.png)

## [SF-048 汇流共线](merge-share/task.md) · L3 构建

让三条周期限供的同料源从不同方向汇入同一台高速涂装机。

预算 26。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 25 件合格品。`python play.py --level SF-048`

[![SF-048 初始画面](merge-share/initial.png)](merge-share/initial.png)

## [SF-049 时窗交接](handover-timed/task.md) · L3 维修

利用交替供料窗与逐窗记录，诊断缺裁切与慢涂装两处缺陷，两格内修复。

预算 42，最多改 2 格。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 25 件合格品。`python play.py --level SF-049`

[![SF-049 初始画面](handover-timed/initial.png)](handover-timed/initial.png)

## [SF-050 双色拼合](two-tone-fusion/task.md) · L3 构建

两路半片分别裁切转向染色，再在融合机拼合整件。

预算 54。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 25 件合格品。`python play.py --level SF-050`

[![SF-050 初始画面](two-tone-fusion/initial.png)](two-tone-fusion/initial.png)

## [SF-051 蓄流配对](buffered-pairing/task.md) · L3 构建

在交替供料窗下用两条带缓冲的支路为融合机持续配对互补星形象限。

预算 34。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 25 件合格品。`python play.py --level SF-051`

[![SF-051 初始画面](buffered-pairing/initial.png)](buffered-pairing/initial.png)

## [SF-052 叠后单涂](stack-then-paint/task.md) · L2 构建

先叠层再用一台高速涂装机整体染色，利用涂装作用于整件所有层。

预算 36。预热 40 拍，连续 3 个窗口，每窗 60 拍、至少 25 件合格品。`python play.py --level SF-052`

[![SF-052 初始画面](stack-then-paint/initial.png)](stack-then-paint/initial.png)

## [shift-dispatch-v4-rebook 双票连续供货班 · 联检改期](../candidate_v4/v4-rebook-order.md) · L4 调度

统筹四辆周转车和两种通知分支，先保供最优，再以最少改签完成两份报价。17 个发运窗口、4 辆车、最多 100 次操作；初始排班、LOCAL 和 FULL 报价均须达标。

`python play.py --level shift-dispatch-v4-rebook`，菜单快捷键 `V4`。

[![独立调度初始画面](../candidate_v4/initial.png)](../candidate_v4/initial.png)
