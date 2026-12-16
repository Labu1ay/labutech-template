using System.Collections.Generic;
using LabutechTemplate.Localization.Data;
using Sirenix.OdinInspector;
using Sirenix.Serialization;
using UnityEngine;

namespace LabutechTemplate.Localization.Configs
{
  [CreateAssetMenu(fileName = "LanguagesSettingsConfig", menuName = "configs/Localization/LanguagesSettingsConfig", order = 0)]
  public class LanguagesSettingsConfig : SerializedScriptableObject
  {
    [OdinSerialize] private Dictionary<string, LanguageSettings> _languageSettings = new Dictionary<string, LanguageSettings>();

    public string GetCorrectLanguageText(string language) => _languageSettings[language].LanguageText;
    
    public Sprite GetLanguageFlagSprite(string language)  => _languageSettings[language].LanguageFlagSprite;
  }
}