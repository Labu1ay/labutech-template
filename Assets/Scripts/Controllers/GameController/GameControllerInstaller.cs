using Zenject;

namespace LabutechTemplate.Controllers
{
  public class GameControllerInstaller : MonoInstaller
  {
    public override void InstallBindings() 
    {
      Container.BindInterfacesAndSelfTo<GameController>().AsSingle();
    }
  }
}