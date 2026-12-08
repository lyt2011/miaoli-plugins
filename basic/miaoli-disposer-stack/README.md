# miaoli-disposer-stack

喵璃的 disposer 清理栈：同步 / 异步 disposer 混用，LIFO 逆序清理，单条可撤销（只移除、不执行），报错合并抛出。

## 安装

需要 Python >= 3.12。

```bash
pip install miaoli-disposer-stack
```

源码安装需在包目录（含 `pyproject.toml`）执行：

```bash
pip install .
```

## 依赖

无第三方依赖（`dependencies = []`）。

## 用法

```python
import asyncio

from miaoli_disposer_stack import DisposerStack


async def main() -> None:
	
	stack = DisposerStack()
	
	# 同步 disposer
	stack.add(lambda: print("撤销 A"))
	
	# 异步 disposer
	async def undo_b() -> None:
		print("撤销 B")
	
	stack.add(undo_b)
	
	# 逆序清理全部 报错会合并成 ExceptionGroup
	await stack.aclose()


asyncio.run(main())
```

`add()` 会返回一个 `cancel_add()` 闭包，用来**只把这一次注册从栈里摘掉**，它不会执行 disposer。单独用要自己建栈：

```python
import asyncio

from miaoli_disposer_stack import DisposerStack


async def main() -> None:
	
	stack = DisposerStack()
	cancel_a = stack.add(lambda: print("撤销 A"))
	
	cancel_a()            # 只是移除 A，不会打印「撤销 A」
	await stack.aclose()  # 此时栈里已经没有 A，不会被清理


asyncio.run(main())
```

## 接口

| 成员 | 说明 |
| --- | --- |
| `add(disposer) -> Disposer` | 注册 disposer，返回**撤销这一次注册**的 `cancel_add()` 闭包（只移除，不执行；调用 `cancel_add()` 本身返回 `None`） |
| `disposers` | 当前仍在栈内的 disposer 元组 `Tuple[Disposer, ...]`，顺序即注册顺序 |
| `aclose()` | 逆序执行全部剩余 disposer，执行完清空栈 |

## 约定

- **`add` 只是追加 + 返回撤销闭包**：`add(disposer)` 把 disposer 追加进内部 list，返回一个 `cancel_add()` 闭包。
- **`cancel_add()` 只移除、不执行**：它只做一件事——如果这个 disposer 还在 list 里，就把它移除。**不执行 disposer，不返回任何值（`None`）**。
- **按相等性移除，同一函数注册多次分不清**：`cancel_add()` 用的是 `in` / `list.remove(disposer)`，按相等性判断，**没有 token**。同一个函数对象注册两次时，两个 cancel 闭包操作的是同一个对象，分不清哪次是哪次：
  - 每个闭包**调用一次**只会移除其中一条（两条都在时，删完还剩一条）；
  - 但**同一个闭包连调两次会把剩下的那条也删掉**（2 → 1 → 0）。所以「幂等」只对「这次注册」成立，不代表只能删一条。
- **`aclose` 逆序执行剩下的全部 disposer**：同步 / 异步按**返回值**判断，`isawaitable(output)` 为真才 `await`。不用 `iscoroutinefunction`——`lambda: undo_b()` 这种同步函数也会返回协程，按函数判会漏掉。
- **单个失败不中断**：所有异常收集完，最后以 `ExceptionGroup` 一次性抛出。
- **`aclose` 幂等**：执行完即清空栈，重复调用不会重复执行。

## 类型

`Disposer = Callable[[], Awaitable[Any] | None]`，从包根 `miaoli_disposer_stack` 导入（`__all__` 是 `DisposerStack` 和 `Disposer`）：

```python
from miaoli_disposer_stack import Disposer
```
