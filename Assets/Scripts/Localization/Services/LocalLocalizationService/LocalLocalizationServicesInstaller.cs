using Zenject;

namespace LabutechTemplate.Localization.Services
{
  public class LocalLocalizationServicesInstaller : MonoInstaller
  {
    public override void InstallBindings()
    {
      Container.BindInterfacesAndSelfTo<LocalLocalizationService>().AsSingle();
    }
  }
}