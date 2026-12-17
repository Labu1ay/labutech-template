using System;
using UnityEngine;

namespace LabutechTemplate.InputSystem.Services
{
  public interface IInputService
  {
    event Action<bool> IsTouchDown;
    Vector3 MousePosition { get; }
    bool IsInputting { get; }
    Vector2 Axis { get; }
    bool IsInputLocked { get; }
    void SetInputLockedStatus(bool isLocked);
  }
}