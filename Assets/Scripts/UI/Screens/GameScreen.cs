using LabutechTemplate.Core.Services;
using LabutechTemplate.Localization;
using LabutechTemplate.Localization.Services;
using LabutechTemplate.UI.ScreenSystem;
using TMPro;
using UniRx;
using UnityEngine;
using UnityEngine.UI;
using Zenject;
using Screen = LabutechTemplate.UI.ScreenSystem.Screen;

namespace LabutechTemplate.UI.Screens
{
  public class GameScreen : Screen
  {
    [Inject] private readonly IScreenManager _screenManager;
    [Inject] private readonly ISceneLoaderService _sceneLoaderService;
    [Inject] private readonly IGameStateService _gameStateService;
    [Inject] private readonly ILocalLocalizationService _localLocalizationService;
    [Inject] private readonly IAudioService _audioService;
    
    [SerializeField] private Button _settingsButton;
    [SerializeField] private Button _menuButton;
    
    [SerializeField] private TextMeshProUGUI _levelText;

    private CompositeDisposable _disposables = new CompositeDisposable();

    private void Start()
    {
      _settingsButton
        .OnClickAsObservable()
        .Subscribe(_ =>
        {
          _screenManager.ShowScreen<SettingsScreen>();
          _audioService.PlaySound(ClipNames.UI_Click);
        })
        .AddTo(_disposables);
      
      _menuButton
        .OnClickAsObservable()
        .Subscribe(_ =>
        {
          _sceneLoaderService.Load(Constants.MENU_SCENE_NAME);
          _audioService.PlaySound(ClipNames.UI_Click);
        })
        .AddTo(_disposables);

      _levelText.text = _localLocalizationService.SetTranslation(_levelText, Terms.Level, 1);
    }

    private void OnDestroy()
    {
      _disposables?.Clear();
    }
  }
}
