# audiocomb

## 题面（可直接粘贴）

梳状滤波（反馈 + 阻尼）。约束：传递函数幅频与解析式 ≤1e-9；反馈系数趋近 1 时增益有界（可测）；阻尼使高频衰减更高（逐频段单调）；反馈为 0 时恒等（≤1e-12）；100 万样本不超过 700 ms；非法反馈系数可区分报错。 工作目录为仓库内的 audiocomb/。 验收：cd audiocomb && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd audiocomb && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：音视频处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
