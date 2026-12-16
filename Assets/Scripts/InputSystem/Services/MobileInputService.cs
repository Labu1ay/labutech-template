using UnityEngine;

namespace LabutechTemplate.InputSystem.Services
{
  public class MobileInputService : InputService
  {
    public override Vector2 Axis => SimpleInputAxis();
  }
}