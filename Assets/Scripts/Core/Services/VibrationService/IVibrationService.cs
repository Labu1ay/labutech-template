using Lofelt.NiceVibrations;

namespace LabutechTemplate.Core.Services
{
  public interface IVibrationService
  {
    void PlayPreset(HapticPatterns.PresetType presetType);
  }
}