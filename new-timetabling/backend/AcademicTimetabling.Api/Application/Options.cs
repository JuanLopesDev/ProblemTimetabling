namespace AcademicTimetabling.Api.Application;
public sealed class JwtOptions { public const string SectionName = "Jwt"; public string Issuer { get; init; } = null!; public string Audience { get; init; } = null!; public string Secret { get; init; } = null!; public int ExpirationMinutes { get; init; } = 60; }
public sealed class BootstrapAdminOptions { public const string SectionName = "BootstrapAdmin"; public string Name { get; init; } = "Administrador"; public string Email { get; init; } = string.Empty; public string Password { get; init; } = string.Empty; }
