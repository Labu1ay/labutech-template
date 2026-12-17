using LabutechTemplate.Hero.Configs;
using UnityEngine;
using Zenject;

namespace LabutechTemplate.Hero
{
  public class PlayerInstaller : MonoInstaller
  {
    [SerializeField] private PlayerMovementConfig _playerMovementConfig;
    
    public override void InstallBindings()
    {
      Container.Bind<PlayerMovementConfig>().FromInstance(_playerMovementConfig).AsSingle();
    }
  }
}