using Lofelt.NiceVibrations;

namespace LabutechTemplate.Core.Services
{
  public class VibrationService : IVibrationService
  {
    public void PlayPreset(HapticPatterns.PresetType presetType) => 
      HapticPatterns.PlayPreset(presetType);
  }
}