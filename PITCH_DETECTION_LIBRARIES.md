# 音高检测库对比

## 候选库

### 1. librosa
- **算法**: YIN (librosa.yin), pYIN (librosa.pyin)
- **特点**:
  - 纯 Python 实现，易于安装
  - 基于自相关的改进算法（YIN）
  - 支持多通道音频
  - 默认帧长 2048 样本（22050Hz 采样率下约 93ms）
  - 推荐频率范围：65Hz (C2) - 2093Hz (C7)
- **优点**:
  - 安装简单：`pip install librosa`
  - 文档完善
  - 社区活跃
  - 纯 Python，无 C 依赖
- **缺点**:
  - 纯 Python 实现，速度较慢
  - 不适合实时处理

### 2. aubio
- **算法**: YIN, MPM (McLeod Pitch Method), 等多种方法
- **特点**:
  - C 语言实现，Python 绑定
  - 专为实时音频处理设计
  - 支持多种音高检测算法
  - 输出单位可配置（Hz, MIDI, cent 等）
- **优点**:
  - **速度最快**（C 实现）
  - 实时性能好
  - 支持多种算法可选
  - 内存占用小
- **缺点**:
  - 安装可能需要编译（Windows 上可能有预编译包）
  - 依赖 C 库

### 3. parselmouth (Praat)
- **算法**: Praat 的音高检测算法（基于自相关）
- **特点**:
  - Praat 的 Python 包装器
  - 直接调用 Praat 的 C/C++ 代码
  - 专为语音分析设计
- **优点**:
  - 算法成熟稳定
  - 专为语音优化
  - 输出与 Praat 完全一致
- **缺点**:
  - 安装较复杂
  - 包体积较大
  - 主要针对语音，音乐音高检测可能不如专用库

### 4. pyin (独立库)
- **算法**: pYIN (Probabilistic YIN)
- **特点**:
  - 独立的 pYIN 实现
  - 概率模型，更鲁棒
- **优点**:
  - 准确率高
  - 对噪声鲁棒
- **缺点**:
  - 速度较慢
  - 社区较小

## 性能对比（预估）

| 库 | 速度 | 准确率 | 实时性 | 安装难度 |
|---|---|---|---|---|
| **aubio** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ |
| librosa.yin | ⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| librosa.pyin | ⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐⭐⭐ |
| parselmouth | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐ |

## 推荐方案

### 最佳选择：aubio

**理由**：
1. **速度最快** - C 语言实现，比纯 Python 快 10-50 倍
2. **实时性好** - 专为实时音频处理设计
3. **准确率高** - 支持多种算法（YIN, MPM 等）
4. **轻量级** - 内存占用小
5. **API 简洁** - 易于集成

**安装**：
```bash
uv add aubio
```

**使用示例**：
```python
import aubio
import numpy as np

def detect_pitch_aubio(audio_data, sr=44100):
    """使用 aubio 检测音高"""
    # 创建 pitch 对象
    pitch_detector = aubio.pitch("yin", 2048, 1024, sr)
    pitch_detector.set_unit("Hz")
    pitch_detector.set_tolerance(0.8)
    
    # 转换为 aubio 格式
    samples = audio_data.astype(np.float32)
    
    # 检测音高
    pitch = pitch_detector(samples)[0]
    confidence = pitch_detector.get_confidence()
    
    if confidence < 0.8:
        return None
    
    return pitch
```

### 备选方案：librosa.yin

如果 aubio 安装遇到问题，可以使用 librosa：

```python
import librosa
import numpy as np

def detect_pitch_librosa(audio_data, sr=44100):
    """使用 librosa 检测音高"""
    # 使用 YIN 算法
    pitches, magnitudes = librosa.yin(
        audio_data,
        sr=sr,
        fmin=librosa.note_to_hz('C2'),
        fmax=librosa.note_to_hz('C7'),
        frame_length=2048,
        hop_length=512
    )
    
    # 获取主要音高
    if len(pitches) == 0:
        return None
    
    # 选择置信度最高的帧
    idx = np.argmax(magnitudes)
    pitch = pitches[idx]
    
    if pitch <= 0:
        return None
    
    return pitch
```

## 集成建议

### 1. 优先尝试 aubio

```bash
uv add aubio
```

如果安装成功，使用 aubio 替换当前的 `detect_pitch()` 函数。

### 2. 降级方案：librosa

如果 aubio 安装失败或不可用，使用 librosa：

```bash
uv add librosa
```

### 3. 性能优化

无论使用哪个库，都可以结合以下优化：

1. **减小分析窗口**：从 0.5s 减至 0.2-0.3s
2. **预裁剪静音**：检测开始前裁剪静音部分
3. **后台线程**：已在实现中

### 4. 预期效果

- **当前**：1-3 秒延迟
- **使用 aubio**：0.05-0.1 秒延迟（10-50x 加速）
- **使用 librosa.yin**：0.2-0.5 秒延迟（2-5x 加速）

## 下一步

1. 安装 aubio：`uv add aubio`
2. 测试安装是否成功
3. 替换 `audio.py` 中的 `detect_pitch()` 函数
4. 测试实际性能
5. 如果 aubio 不可用，降级到 librosa
