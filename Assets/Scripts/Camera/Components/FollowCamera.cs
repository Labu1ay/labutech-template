using System;
using LabutechTemplate.Hero.Factory;
using UniRx;
using UnityEngine;
using Zenject;

namespace LabutechTemplate.Camera.Components
{
  public class FollowCamera : MonoBehaviour
  {
    [Inject] private readonly IPlayerFactory _playerFactory;

    private IDisposable _disposable;

    private async void Start()
    {
      var targetTransform = (await _playerFactory.GetPlayerAsync()).transform;
      
      _disposable = Observable.EveryUpdate()
        .Subscribe(_ => transform.position = targetTransform.position);
    }

    private void OnDestroy()
    {
      _disposable?.Dispose();
    }
  }
}