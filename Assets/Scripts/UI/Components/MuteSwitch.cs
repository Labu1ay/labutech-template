using System;
using LabutechTemplate.Core.Services;
using UniRx;
using UnityEngine;
using UnityEngine.UI;
using Zenject;

namespace LabutechTemplate.UI.Components
{
  public class MuteSwitch : MonoBehaviour
  {
    private const string AUDIO_MUTE_KEY = "AudioMute";

    [Inject] private readonly ISavingService _savingService;
    [Inject] private readonly IAudioService _audioService;

    [SerializeField] private Sprite _soundOn;
    [SerializeField] private Sprite _soundOff;

    [SerializeField] private Button _soundButton;
    [SerializeField] private Image _imageSound;

    private SaveContainer<bool> _isSoundActive;

    private IDisposable _disposable;

    private void Start()
    {
      _isSoundActive = _savingService.GetPackage(AUDIO_MUTE_KEY, true);

      SetImage();
      SetAudioListener();

      _disposable = _soundButton.OnClickAsObservable().Subscribe(_ => { PressButtonSound(); });
    }

    private void SetImage() =>
      _imageSound.sprite = _isSoundActive.Item ? _soundOn : _soundOff;

    private void SetAudioListener() => AudioListener.volume = _isSoundActive.Item ? 1 : 0;

    private void PressButtonSound()
    {
      _isSoundActive.Item = !_isSoundActive.Item;

      SetImage();
      SetAudioListener();
      
      _audioService.PlaySound(ClipNames.UI_Click);
    }

    private void OnDestroy()
    {
      _disposable?.Dispose();
      _savingService.SaveKey(AUDIO_MUTE_KEY);
    }
  }
}