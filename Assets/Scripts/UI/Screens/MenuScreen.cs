using LabutechTemplate.Core.Services;
using LabutechTemplate.UI.ScreenSystem;
using UniRx;
using UnityEngine;
using UnityEngine.UI;
using Zenject;
using Screen = LabutechTemplate.UI.ScreenSystem.Screen;

namespace LabutechTemplate.UI.Screens
{
  public class MenuScreen : Screen
  {
    [Inject] private readonly IScreenManager _screenManager;
    [Inject] private readonly ISceneLoaderService _sceneLoaderService;
    [Inject] private readonly IAudioService _audioService;

    [SerializeField] private Button _playButton;
    [SerializeField] private Button _settingsButton;

    private CompositeDisposable _disposables = new CompositeDisposable();

    private void Start()
    {
      _playButton
        .OnClickAsObservable()
        .Subscribe(_ =>
        {
          _sceneLoaderService.Load(Constants.GAME_SCENE_NAME);
          _audioService.PlaySound(ClipNames.UI_Click);
        })
        .AddTo(_disposables);
      
      _settingsButton
        .OnClickAsObservable()
        .Subscribe(_ =>
        {
          _screenManager.ShowScreen<SettingsScreen>();
          _audioService.PlaySound(ClipNames.UI_Click);
        })
        .AddTo(_disposables);
    }

    private void OnDestroy()
    {
      _disposables?.Clear();
    }
  }
}