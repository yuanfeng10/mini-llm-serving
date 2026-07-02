import torch
import torch.nn as nn


class ToyModel(nn.Module):
    def __init__(self) -> None:
        super().__init__()
        self.linear = nn.Linear(
            8, 8
        )  # 一个最简单的神经网络 输入 → 做一点数学计算 → 输出

    def forward(
        self, x: torch.Tensor
    ) -> torch.Tensor:  # pytorch 规定： forward 是模型怎么计算
        return self.linear(x)  #


# 为什么要有 ToyTextGenerator，而不是直接用 ToyModel？
# 因为要封装生成逻辑，而不是直接暴露底层模型
class ToyTextGenerator:  # 真正对外的接口
    def __init__(self) -> None:
        self.model = ToyModel()
        self.model.eval()  # 进入推理模式（不是训练）
        self.model_name = "toy-pytorch-model"

    def generate(  # 模拟LLM生成文本
        self,
        prompt: str,
        max_new_tokens: int = 16,
        temperature: float = 1.0,
    ) -> str:
        with torch.no_grad():  # 关闭梯度计算（节省内存 + 提高速度）
            x = torch.randn(1, 8)
            # random 生成一个batch size = 1， 8维的tensor
            _ = self.model(x)

        # with 等价于下面这段逻辑
        # prev = torch.is_grad_enabled()
        # torch.set_grad_enabled(False)

        # try:
        #     output = model(x)
        # finally:
        #     torch.set_grad_enabled(prev)

        return f"{prompt} ... [generated {max_new_tokens} tokens by toy model]"

    def generate_batch(  # 模拟LLM生成文本
        self,
        prompts: list[str],
        max_new_tokens: list[int],
        temperature: list[float],
    ) -> list[str]:
        batch_size = len(prompts)
        with torch.no_grad():  # 关闭梯度计算（节省内存 + 提高速度）
            x = torch.randn(batch_size, 8)
            # random 生成一个batch size行， 8维特征的tensor
            _ = self.model(x)

        # with 等价于下面这段逻辑
        # prev = torch.is_grad_enabled()
        # torch.set_grad_enabled(False)

        # try:
        #     output = model(x)
        # finally:
        #     torch.set_grad_enabled(prev)
        result = []
        for prompt, max_new_token in zip(prompts, max_new_tokens):
            result.append(
                f"{prompt} ... [generated {max_new_token} tokens by toy model]"
            )

        return result
