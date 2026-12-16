using System;
using UniRx;

namespace LabutechTemplate.Core.Services
{
  public class TimerModel
  {
    public string Id { get; }
    public ReactiveProperty<int> RemainingSeconds { get; }
    public bool IsPaused { get; private set; }
    public DateTime? EndTimeUtc { get; private set; }

    public bool IsFinished => RemainingSeconds.Value <= 0;

    public event Action<string> OnFinished;

    public TimerModel(string id, int durationSeconds, bool startPaused)
    {
      Id = id;
      RemainingSeconds = new ReactiveProperty<int>(Math.Max(0, durationSeconds));

      if (startPaused)
      {
        IsPaused = true;
        EndTimeUtc = null;
      }
      else
      {
        IsPaused = false;
        EndTimeUtc = DateTime.UtcNow.AddSeconds(RemainingSeconds.Value);
      }
    }

    private TimerModel(string id, int remainingSeconds, bool isPaused, DateTime? endTimeUtc)
    {
      Id = id;
      RemainingSeconds = new ReactiveProperty<int>(Math.Max(0, remainingSeconds));
      IsPaused = isPaused;
      EndTimeUtc = endTimeUtc;
    }

    public static TimerModel FromSaveData(TimerSaveData data)
    {
      if (data == null || string.IsNullOrWhiteSpace(data.Id))
        return null;

      if (data.IsPaused)
      {
        var pausedRemaining = Math.Max(0, data.RemainingSeconds);
        if (pausedRemaining <= 0)
          return null;

        return new TimerModel(data.Id, pausedRemaining, true, null);
      }

      DateTime? endTimeUtc = null;
      int remainingSeconds;

      if (data.EndTimeUtcTicks.HasValue)
      {
        endTimeUtc = new DateTime(data.EndTimeUtcTicks.Value, DateTimeKind.Utc);
        remainingSeconds = Math.Max(
          0,
          (int)Math.Ceiling((endTimeUtc.Value - DateTime.UtcNow).TotalSeconds));
      }
      else
      {
        remainingSeconds = Math.Max(0, data.RemainingSeconds);
        endTimeUtc = remainingSeconds > 0
          ? DateTime.UtcNow.AddSeconds(remainingSeconds)
          : null;
      }

      if (remainingSeconds <= 0)
        return null;

      return new TimerModel(data.Id, remainingSeconds, false, endTimeUtc);
    }

    public void Pause()
    {
      if (IsPaused || IsFinished)
        return;

      IsPaused = true;
      RemainingSeconds.Value = Math.Max(0, GetRemainingSeconds());
      EndTimeUtc = null;
    }

    public void Resume()
    {
      if (!IsPaused || IsFinished)
        return;

      IsPaused = false;
      EndTimeUtc = DateTime.UtcNow.AddSeconds(RemainingSeconds.Value);
    }

    public void AddTime(int seconds)
    {
      var newRemaining = Math.Max(0, GetRemainingSeconds() + seconds);
      RemainingSeconds.Value = newRemaining;

      if (newRemaining <= 0)
      {
        Finish();
        return;
      }

      if (!IsPaused)
        EndTimeUtc = DateTime.UtcNow.AddSeconds(newRemaining);
    }

    public void SubtractTime(int seconds) => AddTime(-seconds);

    public void Tick()
    {
      if (IsPaused || EndTimeUtc == null || IsFinished)
        return;

      var remaining = Math.Max(
        0,
        (int)Math.Ceiling((EndTimeUtc.Value - DateTime.UtcNow).TotalSeconds));

      if (remaining <= 0)
      {
        Finish();
      }
      else if (remaining != RemainingSeconds.Value)
      {
        RemainingSeconds.Value = remaining;
      }
    }

    public TimerSaveData ToSaveData()
    {
      var remaining = IsPaused
        ? RemainingSeconds.Value
        : Math.Max(0, GetRemainingSeconds());

      return new TimerSaveData
      {
        Id = Id,
        RemainingSeconds = remaining,
        IsPaused = IsPaused,
        EndTimeUtcTicks = EndTimeUtc?.Ticks
      };
    }

    private int GetRemainingSeconds()
    {
      if (EndTimeUtc == null)
        return RemainingSeconds.Value;

      return Math.Max(
        0,
        (int)Math.Ceiling((EndTimeUtc.Value - DateTime.UtcNow).TotalSeconds));
    }

    private void Finish()
    {
      RemainingSeconds.Value = 0;
      EndTimeUtc = null;
      OnFinished?.Invoke(Id);
    }
  }
}