using LabutechTemplate.Core.Services;
using LabutechTemplate.Localization.Configs;
using LabutechTemplate.Localization.Services;
using TMPro;
using UniRx;
using UnityEngine;
using UnityEngine.UI;
using Zenject;

namespace LabutechTemplate.Localization.UI
{
  public class SwitchLocalizationPanel : MonoBehaviour
  {
    [Inject] private readonly ILocalizationService _localizationService;
    [Inject] private readonly IAudioService _audioService;
    [Inject] private readonly LanguagesSettingsConfig _data;
    
    [SerializeField] private TextMeshProUGUI _currentLocalizationText;
    [SerializeField] private Image _currentLocalizationFlag;
    [SerializeField] private Button _previousButton;
    [SerializeField] private Button _nextButton;
    
    private CompositeDisposable _disposables = new CompositeDisposable();

    private void Start()
    {
      SetCurrentLanguageSettings();
      
      _previousButton
        .OnClickAsObservable().Subscribe(_ =>
        {
          _localizationService.SetPreviousLanguage();
          _audioService.PlaySound(ClipNames.UI_Click);
        })
        .AddTo(_disposables);
      
      _nextButton
        .OnClickAsObservable().Subscribe(_ =>
        {
          _localizationService.SetNextLanguage();
          _audioService.PlaySound(ClipNames.UI_Click);
        })
        .AddTo(_disposables);
      
      _localizationService.LanguageChanged += SetCurrentLanguageSettings;
    }

    private void SetCurrentLanguageSettings()
    {
      _currentLocalizationText.text = _data.GetCorrectLanguageText(_localizationService.CurrentLanguage);
      _currentLocalizationFlag.sprite = _data.GetLanguageFlagSprite(_localizationService.CurrentLanguage);
    }

    private void OnDestroy()
    {
      _disposables?.Clear();
      _localizationService.LanguageChanged -= SetCurrentLanguageSettings;
    }
  }
}