using Cysharp.Threading.Tasks;
using LabutechTemplate.Hero.Components;
using UnityEngine;

namespace LabutechTemplate.Hero.Factory
{
  public interface IPlayerFactory
  {
    Player Player { get; }
    UniTask<Player> CreatePlayer(Vector3 position, Quaternion rotation);
    UniTask<Player> GetPlayerAsync();
  }
}