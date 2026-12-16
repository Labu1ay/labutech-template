using System;
using Cysharp.Threading.Tasks;

namespace LabutechTemplate.Core.Services
{
  public interface ISceneLoaderService {
    string ActiveSceneName { get; }
    UniTaskVoid Load(string name, Action callback = null, Action hideCurtainCallback = null);
  }
}