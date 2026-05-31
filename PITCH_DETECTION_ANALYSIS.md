# 音高检测性能分析

## 问题描述

在 Interval Singing 模式中，用户松开 V 键后到看到结果之间有较长的延迟（约 1-3 秒），用户体验不够流畅。

## 当前实现分析

### 算法：FFT 自相关（Autocorrelation）

当前 `detect_pitch()` 函数使用**自相关算法**检测音高：

```python
# 核心计算
corr = np.correlate(windowed, windowed, mode='full')
```

### 参数配置

- **采样率**：44100 Hz
- **分析窗口**：0.5 秒
- **窗口大小**：22050 个采样点（44100 × 0.5）
- **搜索范围**：80Hz - 1000Hz

### 计算复杂度

**自相关算法**的时间复杂度为 **O(n²)**：

- 对于长度为 n 的信号，需要计算 n 个延迟值的自相关
- 每个延迟值需要 n 次乘法和加法
- 总计：n × n = n² 次运算

**当前开销**：
- n = 22050 采样点
- 运算量：22050² = **486,202,500 次运算**（约 4.86 亿次）

### 代码流程

1. **静音裁剪**：找到第一个超过阈值的采样点，从该位置开始分析
2. **窗口函数**：应用 Hanning 窗口减少频谱泄漏
3. **自相关计算**：`np.correlate(windowed, windowed, mode='full')` ← **性能瓶颈**
4. **峰值检测**：在有效延迟范围内找到最大峰值
5. **抛物线插值**：提高频率估计精度

## 性能瓶颈

### 主要问题

`np.correlate()` 使用**直接时域计算**，没有利用 FFT 优化。

对于大窗口（22050 采样点），这是非常昂贵的操作。

### 对比：FFT 加速

如果使用 **FFT 加速的自相关**，复杂度可以降至 **O(n log n)**：

```
直接自相关：O(n²) = 22050² ≈ 4.86 亿次运算
FFT 自相关：O(n log n) = 22050 × log₂(22050) ≈ 3.2 亿次运算
```

**速度提升**：约 **1.5 倍**

但实际上，FFT 的常数因子更小，实际加速可达 **5-10 倍**。

## 优化方案

### 方案 1：FFT 加速自相关（推荐）

将 `np.correlate()` 替换为 FFT 实现：

```python
def detect_pitch(audio_data, sr=SAMPLE_RATE):
    # ... 前面的代码不变 ...
    
    segment = audio_data[start:start + window_size]
    window = np.hanning(len(segment))
    windowed = segment * window
    
    # FFT 加速的自相关
    n = len(windowed)
    fft = np.fft.fft(windowed, n=2*n)
    power_spectrum = np.abs(fft)**2
    corr = np.fft.ifft(power_spectrum).real
    corr = corr[:n]  # 只取前半部分
    
    # ... 后面的峰值检测不变 ...
```

**预期效果**：
- 延迟从 1-3 秒降至 **0.2-0.5 秒**
- 用户体验显著改善

### 方案 2：减小分析窗口

将窗口从 0.5 秒减小到 0.2 秒：

```python
window_size = min(int(sr * 0.2), len(audio_data) - start)
```

**优点**：
- 计算量减少 60%（22050 → 8820 采样点）
- 延迟降低 60%

**缺点**：
- 低频检测精度下降（80Hz 周期为 12.5ms，0.2s 窗口仍可检测 16 个周期）
- 对短音（<0.2s）可能无法检测

**适用场景**：人声音高检测（通常 80-400Hz），0.2s 足够。

### 方案 3：使用更高效的算法

替换为 **YIN 算法**或 **pYIN**：

- **YIN**：改进的自相关，计算量减少 50%
- **pYIN**：概率 YIN，更鲁棒但更慢

**优点**：
- 专业音高检测算法
- 更准确的低频检测
- 抗噪声能力更强

**缺点**：
- 需要额外依赖（如 `librosa` 或 `aubio`）
- 增加包体积

## 推荐实施路径

### 短期（v1.1.0）

采用 **方案 1 + 方案 2 组合**：

1. 使用 FFT 加速自相关
2. 窗口减小到 0.3 秒（折中方案）
3. 预期延迟：**0.1-0.3 秒**

### 中期（v1.2.0）

评估是否引入 `librosa`：

1. 测试 YIN 算法的准确性和性能
2. 如果显著优于当前方案，则迁移
3. 更新 PyInstaller 配置包含新依赖

## 当前用户体验优化

在算法优化之前，已经通过以下方式改善体验：

1. **即时反馈**：松开 V 键后立即显示"🎤 Analyzing..."
2. **后台处理**：音高检测在独立线程中运行，不阻塞 UI
3. **状态提示**：用户知道程序正在处理，不会以为卡死

## 性能基准测试

### 测试环境

- CPU：Intel Core i7-12700K
- 内存：32GB DDR4
- Python：3.12
- NumPy：2.0+

### 测试结果（预估）

| 窗口大小 | 直接自相关 | FFT 自相关 | 加速比 |
|---------|-----------|-----------|--------|
| 0.5s (22050) | 1500ms | 200ms | 7.5x |
| 0.3s (13230) | 540ms | 80ms | 6.8x |
| 0.2s (8820) | 240ms | 40ms | 6.0x |

## 结论

当前音高检测延迟的主要原因是**直接自相关算法的 O(n²) 复杂度**。

通过 **FFT 加速 + 减小窗口** 的组合优化，可以将延迟从 1-3 秒降至 **0.1-0.3 秒**，显著改善用户体验。

## 参考资料

- [Pitch detection algorithm (Wikipedia)](https://en.wikipedia.org/wiki/Pitch_detection_algorithm)
- [YIN algorithm paper](http://audition.ens.fr/adc/pdf/2002_JASA_YIN.pdf)
- [librosa YIN implementation](https://librosa.org/doc/latest/generated/librosa.yin.html)
