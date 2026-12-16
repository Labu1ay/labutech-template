using System;
using System.Collections.Generic;
using Zenject;

namespace LabutechTemplate.Core.Services
{
 public class TimerService : ITimerService, IInitializable, ITickable, IDisposable
{
    private const string SAVE_KEY = "TimerService_Save";

    private readonly ISavingService _savingService;
    private readonly Dictionary<string, TimerModel> _timers = new();

    private SaveContainer<List<TimerSaveData>> _saveContainer;

    [Inject]
    public TimerService(ISavingService savingService)
    {
        _savingService = savingService;
    }

    public void Initialize()
    {
        _saveContainer = _savingService.GetPackage<List<TimerSaveData>>(SAVE_KEY, new List<TimerSaveData>());
        _saveContainer.Item ??= new List<TimerSaveData>();

        LoadAll();
    }

    public void Tick()
    {
        foreach (var timer in _timers.Values)
            timer.Tick();
    }

    public TimerModel GetOrCreateTimer(string id, int defaultDurationSeconds, bool startPaused = false)
    {
        if (_timers.TryGetValue(id, out var existing))
            return existing;

        return CreateTimer(id, defaultDurationSeconds, startPaused);
    }

    public TimerModel CreateTimer(string id, int durationSeconds, bool startPaused = false)
    {
        if (string.IsNullOrWhiteSpace(id))
            throw new ArgumentException("Timer id is null or empty.", nameof(id));

        if (_timers.TryGetValue(id, out var existing))
            return existing;

        var timer = new TimerModel(id, durationSeconds, startPaused);
        AddInternal(timer);

        SaveAll();
        return timer;
    }

    public bool HasTimer(string id) => _timers.ContainsKey(id);

    public TimerModel GetTimer(string id) =>
        _timers.TryGetValue(id, out var timer) ? timer : null;

    public void RemoveTimer(string id)
    {
        if (!_timers.Remove(id, out var timer))
            return;

        timer.OnFinished -= HandleTimerFinished;
        SaveAll();
    }

    public void Pause(string id)
    {
        if (!_timers.TryGetValue(id, out var timer))
            return;

        timer.Pause();
        SaveAll();
    }

    public void Resume(string id)
    {
        if (!_timers.TryGetValue(id, out var timer))
            return;

        timer.Resume();
        SaveAll();
    }

    public void AddTime(string id, int seconds)
    {
        if (!_timers.TryGetValue(id, out var timer))
            return;

        timer.AddTime(seconds);
        SaveAll();
    }

    public void SubtractTime(string id, int seconds)
    {
        if (!_timers.TryGetValue(id, out var timer))
            return;

        timer.SubtractTime(seconds);
        SaveAll();
    }

    public void SaveAll()
    {
        SyncToContainer();
        _savingService.SaveKey(SAVE_KEY);
    }

    public void LoadAll()
    {
        ClearTimers();

        if (_saveContainer?.Item == null)
            return;

        var hasInvalidOrExpiredData = false;

        foreach (var saveData in _saveContainer.Item)
        {
            var timer = TimerModel.FromSaveData(saveData);

            if (timer == null)
            {
                hasInvalidOrExpiredData = true;
                continue;
            }

            AddInternal(timer);
        }

        SyncToContainer();

        if (hasInvalidOrExpiredData)
            _savingService.SaveKey(SAVE_KEY);
    }

    public void Dispose()
    {
        SaveAll();
        ClearTimers();
    }

    private void AddInternal(TimerModel timer)
    {
        timer.OnFinished += HandleTimerFinished;
        _timers[timer.Id] = timer;
    }

    private void HandleTimerFinished(string id)
    {
        SaveAll();
    }

    private void SyncToContainer()
    {
        if (_saveContainer == null)
            _saveContainer = _savingService.GetPackage(SAVE_KEY, new List<TimerSaveData>());

        _saveContainer.Item ??= new List<TimerSaveData>();
        _saveContainer.Item.Clear();

        foreach (var timer in _timers.Values)
        {
            if (timer.IsFinished)
                continue;

            _saveContainer.Item.Add(timer.ToSaveData());
        }
    }

    private void ClearTimers()
    {
        foreach (var timer in _timers.Values)
            timer.OnFinished -= HandleTimerFinished;

        _timers.Clear();
    }
}
}