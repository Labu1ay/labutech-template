using LabutechTemplate.Core.Services;
using LabutechTemplate.UI.ScreenSystem;
using Sirenix.Utilities;
using UniRx;
using UnityEngine;
using UnityEngine.UI;
using Zenject;
using Screen = LabutechTemplate.UI.ScreenSystem.Screen;

namespace LabutechTemplate.UI.Screens
{
  public class SettingsScreen : Screen
  {
    [Inject] private readonly IScreenManager _screenManager;
    [Inject] private readonly IGameStateService _gameStateService;
      
    [SerializeField] private Button[] _closeButtons;
    
    private CompositeDisposable _disposables = new CompositeDisposable();
    
    private GameStateType _previousStateType;

    private void OnEnable()
    {
      _previousStateType = _gameStateService.GameState.Value;
      _gameStateService.SetGameState(GameStateType.SETTINGS);
    }

    private void Start()
    {
      _closeButtons.ForEach(b => 
        b.OnClickAsObservable()
          .Subscribe(_ =>
          {
            _screenManager.HideScreen<SettingsScreen>();
            _gameStateService.SetGameState(_previousStateType);
          })
          .AddTo(_disposables));
    }

    private void OnDestroy()
    {
      _disposables?.Clear();
    }
  }
}