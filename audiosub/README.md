# audiosub

## 题面（可直接粘贴）

次低音增强（分频 + 相位对齐）。约束：分频点处两路增益和为 1 且过渡带解析 ≤1e-9；低频合成后相位与主路对齐（互相关峰 ≤1 采样）；总能量与输入差 ≤1%；增益为 0 时恒等（≤1e-12）；100 万样本不超过 600 ms；非法分频点可区分报错。 工作目录为仓库内的 audiosub/。 验收：cd audiosub && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd audiosub && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：音视频处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
