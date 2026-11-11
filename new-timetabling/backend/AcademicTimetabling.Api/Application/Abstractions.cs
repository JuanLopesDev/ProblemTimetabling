using AcademicTimetabling.Api.Domain;

namespace AcademicTimetabling.Api.Application;

public sealed class DomainValidationException(string message) : Exception(message);
public interface IAuthService { Task<LoginResponse> LoginAsync(LoginRequest request, CancellationToken cancellationToken); }
public interface IScheduleService { Task<ScheduleEntry> CreateAsync(ScheduleEntryRequest request, CancellationToken cancellationToken); Task UpdateAsync(Guid id, ScheduleEntryRequest request, CancellationToken cancellationToken); }
public interface IDatabaseSeeder { Task SeedAdminAsync(); }
