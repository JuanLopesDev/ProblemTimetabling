using AcademicTimetabling.Api.Application;
using AcademicTimetabling.Api.Domain;
using AcademicTimetabling.Api.Infrastructure;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;

namespace AcademicTimetabling.Api.Controllers;

[ApiController, Authorize, Route("api/dashboard")]
public sealed class DashboardController(TimetablingDbContext db) : ControllerBase
{
    [HttpGet] public async Task<DashboardResponse> Get(CancellationToken ct) => new(await db.Courses.CountAsync(ct), await db.Professors.CountAsync(ct), await db.Subjects.CountAsync(ct), await db.ScheduleEntries.CountAsync(ct));
}

[ApiController, Authorize, Route("api/courses")]
public sealed class CoursesController(TimetablingDbContext db) : ControllerBase
{
    [HttpGet] public Task<List<Course>> List(CancellationToken ct) => db.Courses.AsNoTracking().OrderBy(x => x.Name).ToListAsync(ct);
    [HttpGet("{id:guid}")] public async Task<ActionResult<Course>> Get(Guid id, CancellationToken ct) => await db.Courses.FindAsync([id], ct) is { } item ? item : NotFound();
    [HttpPost] public async Task<ActionResult<Course>> Create(CourseRequest request, CancellationToken ct) { var item = new Course { Name = request.Name.Trim(), Code = request.Code.Trim().ToUpperInvariant() }; db.Courses.Add(item); await db.SaveChangesAsync(ct); return CreatedAtAction(nameof(Get), new { item.Id }, item); }
    [HttpPut("{id:guid}")] public async Task<IActionResult> Update(Guid id, CourseRequest request, CancellationToken ct) { var item = await db.Courses.FindAsync([id], ct); if (item is null) return NotFound(); item.Name = request.Name.Trim(); item.Code = request.Code.Trim().ToUpperInvariant(); await db.SaveChangesAsync(ct); return NoContent(); }
    [HttpDelete("{id:guid}")] public async Task<IActionResult> Delete(Guid id, CancellationToken ct) { var item = await db.Courses.FindAsync([id], ct); if (item is null) return NotFound(); db.Courses.Remove(item); await db.SaveChangesAsync(ct); return NoContent(); }
}

[ApiController, Authorize, Route("api/professors")]
public sealed class ProfessorsController(TimetablingDbContext db) : ControllerBase
{
    [HttpGet] public Task<List<Professor>> List(CancellationToken ct) => db.Professors.AsNoTracking().OrderBy(x => x.Name).ToListAsync(ct);
    [HttpGet("{id:guid}")] public async Task<ActionResult<Professor>> Get(Guid id, CancellationToken ct) => await db.Professors.FindAsync([id], ct) is { } item ? item : NotFound();
    [HttpPost] public async Task<ActionResult<Professor>> Create(ProfessorRequest request, CancellationToken ct) { var item = new Professor { Name = request.Name.Trim(), Email = request.Email.Trim().ToLowerInvariant(), Registration = request.Registration.Trim().ToUpperInvariant() }; db.Professors.Add(item); await db.SaveChangesAsync(ct); return CreatedAtAction(nameof(Get), new { item.Id }, item); }
    [HttpPut("{id:guid}")] public async Task<IActionResult> Update(Guid id, ProfessorRequest request, CancellationToken ct) { var item = await db.Professors.FindAsync([id], ct); if (item is null) return NotFound(); item.Name = request.Name.Trim(); item.Email = request.Email.Trim().ToLowerInvariant(); item.Registration = request.Registration.Trim().ToUpperInvariant(); await db.SaveChangesAsync(ct); return NoContent(); }
    [HttpDelete("{id:guid}")] public async Task<IActionResult> Delete(Guid id, CancellationToken ct) { var item = await db.Professors.FindAsync([id], ct); if (item is null) return NotFound(); db.Professors.Remove(item); await db.SaveChangesAsync(ct); return NoContent(); }
}

[ApiController, Authorize, Route("api/subjects")]
public sealed class SubjectsController(TimetablingDbContext db) : ControllerBase
{
    [HttpGet] public Task<List<Subject>> List(CancellationToken ct) => db.Subjects.AsNoTracking().OrderBy(x => x.Name).ToListAsync(ct);
    [HttpGet("{id:guid}")] public async Task<ActionResult<Subject>> Get(Guid id, CancellationToken ct) => await db.Subjects.FindAsync([id], ct) is { } item ? item : NotFound();
    [HttpPost] public async Task<ActionResult<Subject>> Create(SubjectRequest request, CancellationToken ct) { await RequireAsync(db.Courses, request.CourseId, "Curso", ct); var item = new Subject { Name = request.Name.Trim(), Code = request.Code.Trim().ToUpperInvariant(), WorkloadHours = request.WorkloadHours, CourseId = request.CourseId }; db.Subjects.Add(item); await db.SaveChangesAsync(ct); return CreatedAtAction(nameof(Get), new { item.Id }, item); }
    [HttpPut("{id:guid}")] public async Task<IActionResult> Update(Guid id, SubjectRequest request, CancellationToken ct) { var item = await db.Subjects.FindAsync([id], ct); if (item is null) return NotFound(); await RequireAsync(db.Courses, request.CourseId, "Curso", ct); item.Name = request.Name.Trim(); item.Code = request.Code.Trim().ToUpperInvariant(); item.WorkloadHours = request.WorkloadHours; item.CourseId = request.CourseId; await db.SaveChangesAsync(ct); return NoContent(); }
    [HttpDelete("{id:guid}")] public async Task<IActionResult> Delete(Guid id, CancellationToken ct) { var item = await db.Subjects.FindAsync([id], ct); if (item is null) return NotFound(); db.Subjects.Remove(item); await db.SaveChangesAsync(ct); return NoContent(); }
    private static async Task RequireAsync<TEntity>(DbSet<TEntity> set, Guid id, string name, CancellationToken ct) where TEntity : class { if (await set.FindAsync([id], ct) is null) throw new DomainValidationException($"{name} inválido."); }
}

[ApiController, Authorize, Route("api/time-slots")]
public sealed class TimeSlotsController(TimetablingDbContext db) : ControllerBase
{
    [HttpGet] public Task<List<TimeSlot>> List(CancellationToken ct) => db.TimeSlots.AsNoTracking().OrderBy(x => x.Weekday).ThenBy(x => x.StartTime).ToListAsync(ct);
    [HttpGet("{id:guid}")] public async Task<ActionResult<TimeSlot>> Get(Guid id, CancellationToken ct) => await db.TimeSlots.FindAsync([id], ct) is { } item ? item : NotFound();
    [HttpPost] public async Task<ActionResult<TimeSlot>> Create(TimeSlotRequest request, CancellationToken ct) { Validate(request); var item = new TimeSlot { Weekday = request.Weekday, StartTime = request.StartTime, EndTime = request.EndTime }; db.TimeSlots.Add(item); await db.SaveChangesAsync(ct); return CreatedAtAction(nameof(Get), new { item.Id }, item); }
    [HttpPut("{id:guid}")] public async Task<IActionResult> Update(Guid id, TimeSlotRequest request, CancellationToken ct) { Validate(request); var item = await db.TimeSlots.FindAsync([id], ct); if (item is null) return NotFound(); item.Weekday = request.Weekday; item.StartTime = request.StartTime; item.EndTime = request.EndTime; await db.SaveChangesAsync(ct); return NoContent(); }
    [HttpDelete("{id:guid}")] public async Task<IActionResult> Delete(Guid id, CancellationToken ct) { var item = await db.TimeSlots.FindAsync([id], ct); if (item is null) return NotFound(); db.TimeSlots.Remove(item); await db.SaveChangesAsync(ct); return NoContent(); }
    private static void Validate(TimeSlotRequest request) { if (request.Weekday is DayOfWeek.Sunday || request.EndTime <= request.StartTime) throw new DomainValidationException("A faixa deve ter dia letivo e término posterior ao início."); }
}

[ApiController, Authorize, Route("api/class-groups")]
public sealed class ClassGroupsController(TimetablingDbContext db) : ControllerBase
{
    [HttpGet] public Task<List<ClassGroup>> List(CancellationToken ct) => db.ClassGroups.AsNoTracking().OrderBy(x => x.Semester).ThenBy(x => x.Name).ToListAsync(ct);
    [HttpGet("{id:guid}")] public async Task<ActionResult<ClassGroup>> Get(Guid id, CancellationToken ct) => await db.ClassGroups.FindAsync([id], ct) is { } item ? item : NotFound();
    [HttpPost] public async Task<ActionResult<ClassGroup>> Create(ClassGroupRequest request, CancellationToken ct) { await ValidateReferences(request, ct); var item = new ClassGroup { Name = request.Name.Trim(), Semester = request.Semester, SubjectId = request.SubjectId, ProfessorId = request.ProfessorId }; db.ClassGroups.Add(item); await db.SaveChangesAsync(ct); return CreatedAtAction(nameof(Get), new { item.Id }, item); }
    [HttpPut("{id:guid}")] public async Task<IActionResult> Update(Guid id, ClassGroupRequest request, CancellationToken ct) { var item = await db.ClassGroups.FindAsync([id], ct); if (item is null) return NotFound(); await ValidateReferences(request, ct); item.Name = request.Name.Trim(); item.Semester = request.Semester; item.SubjectId = request.SubjectId; item.ProfessorId = request.ProfessorId; await db.SaveChangesAsync(ct); return NoContent(); }
    [HttpDelete("{id:guid}")] public async Task<IActionResult> Delete(Guid id, CancellationToken ct) { var item = await db.ClassGroups.FindAsync([id], ct); if (item is null) return NotFound(); db.ClassGroups.Remove(item); await db.SaveChangesAsync(ct); return NoContent(); }
    private async Task ValidateReferences(ClassGroupRequest request, CancellationToken ct) { if (request.Semester < 1) throw new DomainValidationException("Semestre deve ser positivo."); if (await db.Subjects.FindAsync([request.SubjectId], ct) is null) throw new DomainValidationException("Disciplina inválida."); if (await db.Professors.FindAsync([request.ProfessorId], ct) is null) throw new DomainValidationException("Professor inválido."); }
}

[ApiController, Authorize, Route("api/schedule-entries")]
public sealed class ScheduleEntriesController(TimetablingDbContext db, IScheduleService scheduleService) : ControllerBase
{
    [HttpGet] public Task<List<ScheduleEntry>> List(CancellationToken ct) => db.ScheduleEntries.AsNoTracking().OrderBy(x => x.TimeSlot.Weekday).ThenBy(x => x.TimeSlot.StartTime).ToListAsync(ct);
    [HttpGet("{id:guid}")] public async Task<ActionResult<ScheduleEntry>> Get(Guid id, CancellationToken ct) => await db.ScheduleEntries.FindAsync([id], ct) is { } item ? item : NotFound();
    [HttpPost] public async Task<ActionResult<ScheduleEntry>> Create(ScheduleEntryRequest request, CancellationToken ct) { var item = await scheduleService.CreateAsync(request, ct); return CreatedAtAction(nameof(Get), new { item.Id }, item); }
    [HttpPut("{id:guid}")] public async Task<IActionResult> Update(Guid id, ScheduleEntryRequest request, CancellationToken ct) { await scheduleService.UpdateAsync(id, request, ct); return NoContent(); }
    [HttpDelete("{id:guid}")] public async Task<IActionResult> Delete(Guid id, CancellationToken ct) { var item = await db.ScheduleEntries.FindAsync([id], ct); if (item is null) return NotFound(); db.ScheduleEntries.Remove(item); await db.SaveChangesAsync(ct); return NoContent(); }
}
