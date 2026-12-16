using System;
using UnityEngine;

namespace LabutechTemplate.Core.Services
{
  public interface IInputService
  {
    event Action<bool> IsTouchDown;
    Vector3 MousePosition { get; }
  }
}