using System.ComponentModel.DataAnnotations;

namespace AcademicTimetabling.Api.Application;

public sealed record CourseRequest([property: Required, StringLength(150)] string Name, [property: Required, StringLength(20)] string Code);
public sealed record ProfessorRequest([property: Required, StringLength(150)] string Name, [property: Required, EmailAddress] string Email, [property: Required, StringLength(20)] string Registration);
public sealed record SubjectRequest([property: Required, StringLength(150)] string Name, [property: Required, StringLength(20)] string Code, [property: Range(1, int.MaxValue)] int WorkloadHours, Guid CourseId);
public sealed record TimeSlotRequest(DayOfWeek Weekday, TimeOnly StartTime, TimeOnly EndTime);
public sealed record ClassGroupRequest([property: Required, StringLength(50)] string Name, [property: Range(1, int.MaxValue)] int Semester, Guid SubjectId, Guid ProfessorId);
public sealed record ScheduleEntryRequest(Guid ClassGroupId, Guid TimeSlotId);
public sealed record LoginRequest([property: Required, EmailAddress] string Email, [property: Required] string Password);
public sealed record UserResponse(Guid Id, string Name, string Email, string Role);
public sealed record LoginResponse(string AccessToken, DateTimeOffset ExpiresAt, UserResponse User);
public sealed record DashboardResponse(int Courses, int Professors, int Subjects, int ScheduleEntries);
