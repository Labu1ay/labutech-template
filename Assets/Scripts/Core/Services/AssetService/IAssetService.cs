using Cysharp.Threading.Tasks;
using UnityEngine;
using Zenject;

namespace LabutechTemplate.Core.Services
{
  public interface IAssetService {
    GameObject Instantiate(string path, DiContainer diContainer, Transform parent = null);
    GameObject Instantiate(string path, DiContainer diContainer, Vector3 position, Quaternion rotation, Transform parent = null);
    T Instantiate<T>(string path, DiContainer diContainer, Transform parent = null);
    UniTask<T> InstantiateAsync<T>(string path, DiContainer container, Transform parent = null);
    UniTask<T> InstantiateAsync<T>(string path, DiContainer container, Vector3 position, Quaternion rotation, Transform parent = null);
    T Instantiate<T>(string path, DiContainer diContainer,  Vector3 position, Quaternion rotation, Transform parent = null);
    T Instantiate<T>(T prefab, DiContainer diContainer, Transform parent = null) where T : Component;
    T Instantiate<T>(T prefab, DiContainer diContainer, Vector3 position, Quaternion rotation, Transform parent = null) where T : Component;
    T Load<T>(string path);
    public UniTaskVoid UnloadUnusedAssets();
    T BaseLoad<T>(string path) where T : Object;
  }
}