# audiotube

## 题面（可直接粘贴）

电子管饱和（非对称 + 偶次谐波）。约束：传递曲线非对称（正负半周增益不同，可测）且单调不减；偶次谐波比奇次不低于解析值（≤1e-9）；输入 0 时输出为 0（≤1e-12）；驱动增大时 THD 单调上升；100 万样本不超过 700 ms；非法驱动可区分报错。 工作目录为仓库内的 audiotube/。 验收：cd audiotube && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd audiotube && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：音视频处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
