using Zenject;

namespace LabutechTemplate.Hero.Factory
{
  public class PlayerFactoryInstaller : MonoInstaller
  {
    public override void InstallBindings()
    {
      Container.Bind<IPlayerFactory>().To<PlayerFactory>().AsSingle();
    }
  }
}