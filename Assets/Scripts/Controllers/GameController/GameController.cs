using LabutechTemplate.Core.Services;
using LabutechTemplate.UI.Screens;
using LabutechTemplate.UI.ScreenSystem;
using Zenject;

namespace LabutechTemplate.Controllers
{
  public class GameController : IInitializable
  {
    private readonly GameStateService _gameStateService;
    private readonly IScreenManager _screenManager;

    [Inject]
    public GameController(GameStateService gameStateService, IScreenManager screenManager)
    {
      _gameStateService = gameStateService;
      _screenManager = screenManager;
    }

    public void Initialize()
    {
      _gameStateService.SetGameState(GameStateType.GAME);
      _screenManager.ShowScreen<GameScreen>();
    }
  }
}