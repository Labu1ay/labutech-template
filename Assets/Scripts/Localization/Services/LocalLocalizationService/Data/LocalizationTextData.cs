using UnityEngine.UI;

namespace LabutechTemplate.Localization.Services
{
  public struct LocalizationTextData
  {
    public Text Text;
    public string Term;
    public object[] Args;

    public LocalizationTextData(Text text, string term, object[] args)
    {
      Text = text;
      Term = term;
      Args = args;
    }
  }
}