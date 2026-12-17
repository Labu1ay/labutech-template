using Cysharp.Threading.Tasks;
using LabutechTemplate.Core.Services;
using LabutechTemplate.Hero.Components;
using UnityEngine;
using Zenject;

namespace LabutechTemplate.Hero.Factory
{
  public class PlayerFactory : IPlayerFactory
  {
    private const string PLAYER_PATH = "Player";
    
    [Inject] private readonly IAssetService _assetService;
    [Inject] private readonly DiContainer _diContainer;

    public Player Player { get; private set; }
    
    public async UniTask<Player> CreatePlayer(Vector3 position, Quaternion rotation)
    {
      Player = await _assetService.InstantiateAsync<Player>(PLAYER_PATH, _diContainer, position, rotation);
      return Player;
    }

    public async UniTask<Player> GetPlayerAsync()
    {
      await UniTask.WaitWhile(() => Player == null);
      return Player;
    }
  }
}