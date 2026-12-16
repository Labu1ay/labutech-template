namespace LabutechTemplate.Core.Services
{
  public interface ITimerService
  {
    TimerModel GetOrCreateTimer(string id, int defaultDurationSeconds, bool startPaused = false);
    TimerModel CreateTimer(string id, int durationSeconds, bool startPaused = false);
    bool HasTimer(string id);
    TimerModel GetTimer(string id);
    void RemoveTimer(string id);
    void Pause(string id);
    void Resume(string id);
    void AddTime(string id, int seconds);
    void SubtractTime(string id, int seconds);
  }
}