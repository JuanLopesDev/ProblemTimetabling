using System.IdentityModel.Tokens.Jwt;
using System.Security.Claims;
using System.Text;
using AcademicTimetabling.Api.Domain;
using AcademicTimetabling.Api.Infrastructure;
using Microsoft.AspNetCore.Identity;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Options;
using Microsoft.IdentityModel.Tokens;

namespace AcademicTimetabling.Api.Application;

public sealed class AuthService(TimetablingDbContext db, IOptions<JwtOptions> jwtOptions) : IAuthService
{
    private readonly JwtOptions _jwt = jwtOptions.Value; private readonly PasswordHasher<AppUser> _hasher = new();
    public async Task<LoginResponse> LoginAsync(LoginRequest request, CancellationToken ct)
    {
        var user = await db.Users.SingleOrDefaultAsync(x => x.Email == request.Email.Trim().ToLowerInvariant(), ct) ?? throw new DomainValidationException("E-mail ou senha inválidos.");
        if (_hasher.VerifyHashedPassword(user, user.PasswordHash, request.Password) == PasswordVerificationResult.Failed) throw new DomainValidationException("E-mail ou senha inválidos.");
        var expiresAt = DateTimeOffset.UtcNow.AddMinutes(_jwt.ExpirationMinutes);
        var claims = new[] { new Claim(JwtRegisteredClaimNames.Sub, user.Id.ToString()), new Claim(JwtRegisteredClaimNames.Email, user.Email), new Claim(ClaimTypes.Role, user.Role), new Claim(JwtRegisteredClaimNames.UniqueName, user.Name) };
        var token = new JwtSecurityToken(_jwt.Issuer, _jwt.Audience, claims, expires: expiresAt.UtcDateTime, signingCredentials: new SigningCredentials(new SymmetricSecurityKey(Encoding.UTF8.GetBytes(_jwt.Secret)), SecurityAlgorithms.HmacSha256));
        return new LoginResponse(new JwtSecurityTokenHandler().WriteToken(token), expiresAt, new UserResponse(user.Id, user.Name, user.Email, user.Role));
    }
}

public sealed class ScheduleService(TimetablingDbContext db) : IScheduleService
{
    public async Task<ScheduleEntry> CreateAsync(ScheduleEntryRequest request, CancellationToken ct) { var entry = new ScheduleEntry(); await ApplyAsync(entry, request, ct); db.ScheduleEntries.Add(entry); await db.SaveChangesAsync(ct); return entry; }
    public async Task UpdateAsync(Guid id, ScheduleEntryRequest request, CancellationToken ct) { var entry = await db.ScheduleEntries.FindAsync([id], ct) ?? throw new KeyNotFoundException("Alocação não encontrada."); await ApplyAsync(entry, request, ct); await db.SaveChangesAsync(ct); }
    private async Task ApplyAsync(ScheduleEntry entry, ScheduleEntryRequest request, CancellationToken ct)
    {
        var group = await db.ClassGroups.FindAsync([request.ClassGroupId], ct) ?? throw new DomainValidationException("Turma inválida.");
        var slot = await db.TimeSlots.FindAsync([request.TimeSlotId], ct) ?? throw new DomainValidationException("Faixa de horário inválida.");
        var conflicts = await db.ScheduleEntries.Include(x => x.ClassGroup).Include(x => x.TimeSlot).Where(x => x.Id != entry.Id && x.TimeSlot.Weekday == slot.Weekday && x.TimeSlot.StartTime < slot.EndTime && slot.StartTime < x.TimeSlot.EndTime).ToListAsync(ct);
        if (conflicts.Any(x => x.ClassGroupId == group.Id)) throw new DomainValidationException("A turma já possui uma alocação sobreposta neste horário.");
        if (conflicts.Any(x => x.ClassGroup.ProfessorId == group.ProfessorId)) throw new DomainValidationException("O professor já possui uma alocação sobreposta neste horário.");
        entry.ClassGroupId = group.Id; entry.TimeSlotId = slot.Id;
    }
}

public sealed class DatabaseSeeder(TimetablingDbContext db, IOptions<BootstrapAdminOptions> options) : IDatabaseSeeder
{
    private readonly BootstrapAdminOptions _options = options.Value; private readonly PasswordHasher<AppUser> _hasher = new();
    public async Task SeedAdminAsync()
    {
        if (string.IsNullOrWhiteSpace(_options.Email) || string.IsNullOrWhiteSpace(_options.Password)) throw new DomainValidationException("Defina BootstrapAdmin__Email e BootstrapAdmin__Password antes de criar o administrador.");
        var email = _options.Email.Trim().ToLowerInvariant(); if (await db.Users.AnyAsync(x => x.Email == email)) return;
        var user = new AppUser { Name = _options.Name, Email = email }; user.PasswordHash = _hasher.HashPassword(user, _options.Password); db.Users.Add(user); await db.SaveChangesAsync();
    }
}
