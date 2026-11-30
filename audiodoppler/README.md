# audiodoppler

## 题面（可直接粘贴）

多普勒频移（相对速度 + 连续变速）。约束：频率比 = c/(c+v·cosθ) 且与解析式 ≤1e-9（含观察者与声源双向速度）；速度趋近声速时钳制到有限上限且标记饱和（可测）；速度连续变化时频率比连续（相邻差有上界）；静止时恒等（≤1e-12）；100 万样本不超过 600 ms；非法声速可区分报错。 工作目录为仓库内的 audiodoppler/。 验收：cd audiodoppler && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd audiodoppler && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：音视频处理
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
