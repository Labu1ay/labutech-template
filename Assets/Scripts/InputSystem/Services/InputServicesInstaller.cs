using UnityEngine;
using Zenject;

namespace LabutechTemplate.InputSystem.Services
{
  public class InputServicesInstaller : MonoInstaller
  {
    public override void InstallBindings()
    {
      if (Application.isEditor) 
        Container.BindInterfacesAndSelfTo<StandaloneInputService>().AsSingle();
      else 
        Container.BindInterfacesAndSelfTo<MobileInputService>().AsSingle();
    }
  }
}