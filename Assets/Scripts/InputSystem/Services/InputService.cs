using System;
using UniRx;
using UnityEngine;
using Zenject;

namespace LabutechTemplate.InputSystem.Services
{
  public abstract class InputService : IInputService, IInitializable, ILateDisposable
  {
    protected const string Horizontal = "Horizontal";
    protected const string Vertical = "Vertical";

    public event Action<bool> IsTouchDown;
    
    public Vector3 MousePosition => Input.mousePosition;
    public bool IsInputting => Input.anyKey;
    public abstract Vector2 Axis { get; }
    public bool IsInputLocked { get; private set; }
    
    private IDisposable _disposable;
    
    public void Initialize()
    {
      _disposable = Observable.EveryUpdate().Subscribe(_ =>
      {
        if(Input.GetMouseButtonDown(0)) IsTouchDown?.Invoke(true);
        else if(Input.GetMouseButtonUp(0)) IsTouchDown?.Invoke(false);
      });
    }

    protected Vector2 SimpleInputAxis() =>
      new(SimpleInput.GetAxis(Horizontal), SimpleInput.GetAxis(Vertical));
    
    public void SetInputLockedStatus(bool isLocked) => 
      IsInputLocked = isLocked;

    public void LateDispose()
    {
      _disposable?.Dispose();
    }
  }
}