using UnityEngine;
using Zenject;

namespace LabutechTemplate.InputSystem.Services
{
  public class InputServicesInstaller : MonoInstaller
  {
    public override void InstallBindings()
    {
      if (Application.isMobilePlatform) 
        Container.BindInterfacesAndSelfTo<MobileInputService>().AsSingle();
      else 
        Container.BindInterfacesAndSelfTo<StandaloneInputService>().AsSingle();
    }
  }
}