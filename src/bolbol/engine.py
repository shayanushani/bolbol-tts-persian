"""Loads a voice model and turns letters into sound. Built on Kyutai's pocket-tts package (MIT)."""
import json
from functools import partial
from pathlib import Path

import torch
import torch.nn.functional as F

FRAME = 1920  # samples in one step of sound, at 24,000 a second


class Letters(torch.nn.Module):
    def __init__(self, count, width):
        super().__init__()
        self.embed = torch.nn.Embedding(count, width)


class Engine:
    def __init__(self, folder):
        from pocket_tts.models.flow_lm import FlowLMModel
        from pocket_tts.models.mimi import build_mimi
        from pocket_tts.modules.mlp import SimpleMLPAdaLN
        from pocket_tts.modules.stateful_module import StatefulModule
        from pocket_tts.modules.transformer import StreamingTransformer
        from pocket_tts.utils.config import Config
        from safetensors.torch import load_file

        folder = Path(folder)
        self.settings = json.loads((folder / "config.json").read_text())
        config = Config(**self.settings["engine"])
        weights = {k: v.float() if v.is_floating_point() else v for k, v in load_file(folder / "model.safetensors").items()}
        part = lambda name: {k[len(name) :]: v for k, v in weights.items() if k.startswith(name)}
        width, size = config.flow_lm.transformer.d_model, config.mimi.quantizer.dimension
        speech = part("speech.")
        self.lm = FlowLMModel(
            conditioner=Letters(speech["conditioner.embed.weight"].shape[0], width),
            flow_net=SimpleMLPAdaLN.from_pydantic_config(config.flow_lm, size, width),
            transformer=StreamingTransformer.from_pydantic_config(config.flow_lm.transformer),
            dim=width, ldim=size, dtype=torch.float32, insert_bos_before_voice=True,
        )
        self.lm.speaker_proj_weight = torch.nn.Parameter(torch.zeros(width, size))
        self.lm.load_state_dict(speech, strict=True)
        self.codec = build_mimi(config.mimi)
        missing, extra = self.codec.load_state_dict(part("codec."), strict=False)
        if extra or any("encoder" not in k and "downsample" not in k for k in missing):
            raise ValueError("this model file doesn't match this version of bolbol")
        self.voices = part("voice.")
        for model in (self.lm, self.codec):
            model.eval().requires_grad_(False)
            for name, module in model.named_modules():
                if isinstance(module, StatefulModule):
                    module._module_absolute_name = name

    @torch.no_grad()
    def speak(self, letters, voice, seed=0):
        """One sentence as a row of numbers, 24,000 a second."""
        from pocket_tts.models.flow_lm import lsd_decode
        from pocket_tts.modules.stateful_module import increment_steps, init_states

        lm, s = self.lm, self.settings
        dice = torch.Generator().manual_seed(seed)
        text = lm.conditioner.embed(torch.tensor(letters))[None]
        start = lm.bos_before_voice
        fronts = [torch.cat([start, F.linear(self.voices[voice][None], lm.speaker_proj_weight), text], 1)]
        if s["guidance"] != 1:
            fronts.append(start)
        longest = int(len(letters) * 1.6) + 25
        states = [init_states(lm, 1, f.shape[1] + longest + 2) for f in fronts]
        last, frames = lm.bos_emb.view(1, 1, -1), []
        for step in range(longest):
            seen = []
            for front, state in zip(fronts, states):
                x = lm.input_linear(last)
                x = torch.cat([front, x], 1) if step == 0 else x
                seen.append(lm.out_norm(lm.transformer(x, state))[:, -1])
                increment_steps(lm, state, increment=x.shape[1])
            h = seen[0] if len(seen) == 1 else seen[1] + s["guidance"] * (seen[0] - seen[1])
            if lm.out_eos(h).item() > s["stop"]:
                break
            noise = s["temperature"] ** 0.5 * torch.randn(1, lm.ldim, generator=dice)
            frame = lsd_decode(partial(lm.flow_net, h), noise, 1)
            frames.append(frame)
            last = frame[:, None]
        if len(frames) < 2:
            return torch.zeros(FRAME)
        z = torch.stack(frames, 1) * lm.emb_std + lm.emb_mean
        room = (z.shape[1] + 8) * round(self.codec.encoder_frame_rate / self.codec.frame_rate)
        return self.codec.decode_from_latent(z, init_states(self.codec, 1, room))[0, 0]
