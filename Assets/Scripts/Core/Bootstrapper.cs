using LabutechTemplate.Core.Services;
using UnityEngine;
using Zenject;

namespace LabutechTemplate.Core
{
  public class Bootstrapper : MonoBehaviour
  {
    [Inject] private readonly ISceneLoaderService _sceneLoaderService;
    [Inject] private readonly IGameStateService _gameStateService;

    private void Start()
    {
      Application.targetFrameRate = 120;

#if !UNITY_EDITOR
        Debug.unityLogger.logEnabled = false;
#endif

      _gameStateService.SetGameState(GameStateType.INITIAL);
      _sceneLoaderService.Load(Constants.MENU_SCENE_NAME);
    }
  }
}