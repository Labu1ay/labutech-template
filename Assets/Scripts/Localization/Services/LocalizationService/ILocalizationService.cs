using System;

namespace LabutechTemplate.Localization.Services
{
  public partial interface ILocalizationService
  {
    event Action LanguageChanged;
    string CurrentLanguage { get; }
    string GetTranslation(string term);
    
    //string SetTranslation(TextMeshProUGUI text, string term, params object[] args);
    
    void SetPreviousLanguage();
    void SetNextLanguage();
  }
}