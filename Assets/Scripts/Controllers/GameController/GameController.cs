using System;
using LabutechTemplate.Core.Services;
using LabutechTemplate.Hero.Factory;
using LabutechTemplate.InputSystem.Services;
using LabutechTemplate.UI.Screens;
using LabutechTemplate.UI.ScreenSystem;
using UniRx;
using UnityEngine;
using Zenject;

namespace LabutechTemplate.Controllers
{
  public class GameController : IInitializable, ILateDisposable
  {
    private readonly GameStateService _gameStateService;
    private readonly IPlayerFactory _playerFactory;
    private readonly IScreenManager _screenManager;
    private readonly IInputService _inputService;
    private readonly IAudioService _audioService;

    private IDisposable _disposable;

    [Inject]
    public GameController(
      GameStateService gameStateService, 
      IPlayerFactory playerFactory, 
      IInputService inputService, 
      IScreenManager screenManager, 
      IAudioService audioService)
    {
      _gameStateService = gameStateService;
      _playerFactory = playerFactory;
      _inputService = inputService;
      _screenManager = screenManager;
      _audioService = audioService;
    }

    public void Initialize()
    {
      _gameStateService.SetGameState(GameStateType.GAME);
      _screenManager.ShowScreen<GameScreen>();
      
      _playerFactory.CreatePlayer(Vector3.zero,  Quaternion.identity);
      _screenManager.ShowScreen<InputHeroScreen>();
      
      _audioService.PlaySound(ClipNames.GameLoop, isLoop: true);

      _disposable = _gameStateService.GameState
        .Subscribe(state => _inputService.SetInputLockedStatus(state == GameStateType.SETTINGS));
    }

    public void LateDispose()
    {
      _disposable?.Dispose();
      _audioService.SmoothStopSound(ClipNames.GameLoop);
    }
  }
}