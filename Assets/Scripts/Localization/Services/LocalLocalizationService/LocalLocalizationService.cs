using System.Collections.Generic;
using TMPro;
using UnityEngine.UI;
using Zenject;

namespace LabutechTemplate.Localization.Services
{
  public class LocalLocalizationService : ILocalLocalizationService, IInitializable, ILateDisposable
  {
    private readonly ILocalizationService  _localizationService;
    
    private List<LocalizationTextMeshProData> _localizationTextMeshProData = new List<LocalizationTextMeshProData>();
    private List<LocalizationTextData> _localizationTextData = new List<LocalizationTextData>();

    [Inject]
    public LocalLocalizationService(ILocalizationService localizationService)
    {
      _localizationService = localizationService;
    }

    public void Initialize()
    {
      _localizationService.LanguageChanged += UpdateTexts;
    }

    public string SetTranslation(TextMeshProUGUI text, string term, params object[] args)
    {
      _localizationTextMeshProData.Add(new LocalizationTextMeshProData(text, term, args));
      return string.Format(_localizationService.GetTranslation(term), args);
    }

    public string SetTranslation(Text text, string term, params object[] args)
    {
      _localizationTextData.Add(new LocalizationTextData(text, term, args));
      return string.Format(_localizationService.GetTranslation(term), args);
    }

    private void UpdateTexts()
    {
      foreach (var textMeshPro in _localizationTextMeshProData) 
        textMeshPro.Text.text = string.Format(_localizationService.GetTranslation(textMeshPro.Term), textMeshPro.Args);

      foreach (var simpleText in _localizationTextData) 
        simpleText.Text.text = string.Format(_localizationService.GetTranslation(simpleText.Term), simpleText.Args);
    }

    public void LateDispose()
    {
      _localizationService.LanguageChanged -= UpdateTexts;
      
      _localizationTextMeshProData.Clear();
      _localizationTextData.Clear();
    }
  }
}