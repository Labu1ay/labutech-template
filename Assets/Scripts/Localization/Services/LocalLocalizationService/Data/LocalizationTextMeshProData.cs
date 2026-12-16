using TMPro;

namespace LabutechTemplate.Localization.Services
{
  public struct LocalizationTextMeshProData
  {
    public TextMeshProUGUI Text;
    public string Term;
    public object[] Args;

    public LocalizationTextMeshProData(TextMeshProUGUI text, string term, object[] args)
    {
      Text = text;
      Term = term;
      Args = args;
    }
  }
}