using Zenject;

namespace LabutechTemplate.Controllers
{
  public class MenuControllerInstaller : MonoInstaller
  {
    public override void InstallBindings()
    {
      Container.BindInterfacesAndSelfTo<MenuController>().AsSingle();
    }
  }
}