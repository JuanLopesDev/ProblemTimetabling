using AcademicTimetabling.Api.Application;
using Microsoft.AspNetCore.Mvc;

namespace AcademicTimetabling.Api.Controllers;
[ApiController, Route("api/auth")]
public sealed class AuthController(IAuthService authService) : ControllerBase
{
    [HttpPost("login")] public Task<LoginResponse> Login(LoginRequest request, CancellationToken ct) => authService.LoginAsync(request, ct);
}
