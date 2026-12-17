using Zenject;

namespace LabutechTemplate.Core.Services
{
  public class CoreServicesInstaller : MonoInstaller
  {
    public override void InstallBindings()
    {
      Container.BindInterfacesAndSelfTo<AssetService>().AsSingle();
      Container.BindInterfacesAndSelfTo<SavingService>().AsSingle();
      Container.BindInterfacesAndSelfTo<AudioService>().AsSingle();
      Container.BindInterfacesAndSelfTo<SceneLoaderService>().AsSingle();
      Container.BindInterfacesAndSelfTo<GameStateService>().AsSingle();
      Container.BindInterfacesAndSelfTo<TimerService>().AsSingle();
      Container.BindInterfacesAndSelfTo<VibrationService>().AsSingle();
    }
  }
}