using System;

namespace LabutechTemplate.Core.Services
{
  [Serializable]
  public sealed class TimerSaveData
  {
    public string Id;
    public int RemainingSeconds;
    public bool IsPaused;
    public long? EndTimeUtcTicks;
  }
}