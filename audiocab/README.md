# audiocab

## 题面（可直接粘贴）

箱体模拟（多段共振 + 阻抗）。约束：共振峰频率与 Q 与解析式 ≤1e-9；各峰增益相加后整体幅频 ≤1e-9；峰数为 0 时恒等（≤1e-12）；输出不产生自激（最大值有界，可测）；100 万样本不超过 800 ms；非法 Q 可区分报错。 工作目录为仓库内的 audiocab/。 验收：cd audiocab && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd audiocab && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：音视频处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
