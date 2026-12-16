using TMPro;
using UnityEngine.UI;

namespace LabutechTemplate.Localization.Services
{
  public interface ILocalLocalizationService
  {
    string SetTranslation(TextMeshProUGUI text, string term, params object[] args);
    string SetTranslation(Text text, string term, params object[] args);
  }
}