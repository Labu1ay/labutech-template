using System.Collections.Generic;
using UnityEngine;
using Zenject;

namespace LabutechTemplate.UI.ScreenSystem
{
  public class ScreenSystemInstaller : MonoInstaller
  {
    [SerializeField] private Canvas _canvas;
    [SerializeField] private List<Screen> _screens;

    public override void InstallBindings()
    {
      Container
        .BindInterfacesAndSelfTo<ScreenFactory>()
        .AsSingle()
        .WithArguments(_screens, _canvas, transform);

      Container.BindInterfacesAndSelfTo<ScreenManager>().AsSingle();
    }
  }
}