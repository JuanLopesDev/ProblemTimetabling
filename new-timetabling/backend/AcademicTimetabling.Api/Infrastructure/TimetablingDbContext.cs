using AcademicTimetabling.Api.Domain;
using Microsoft.EntityFrameworkCore;

namespace AcademicTimetabling.Api.Infrastructure;

public sealed class TimetablingDbContext(DbContextOptions<TimetablingDbContext> options) : DbContext(options)
{
    public DbSet<Course> Courses => Set<Course>(); public DbSet<Professor> Professors => Set<Professor>(); public DbSet<Subject> Subjects => Set<Subject>(); public DbSet<TimeSlot> TimeSlots => Set<TimeSlot>(); public DbSet<ClassGroup> ClassGroups => Set<ClassGroup>(); public DbSet<ScheduleEntry> ScheduleEntries => Set<ScheduleEntry>(); public DbSet<AppUser> Users => Set<AppUser>();
    protected override void OnModelCreating(ModelBuilder model)
    {
        model.Entity<Course>(e => { e.Property(x => x.Name).HasMaxLength(150).IsRequired(); e.Property(x => x.Code).HasMaxLength(20).IsRequired(); e.HasIndex(x => x.Code).IsUnique(); });
        model.Entity<Professor>(e => { e.Property(x => x.Name).HasMaxLength(150).IsRequired(); e.Property(x => x.Email).HasMaxLength(254).IsRequired(); e.Property(x => x.Registration).HasMaxLength(20).IsRequired(); e.HasIndex(x => x.Email).IsUnique(); e.HasIndex(x => x.Registration).IsUnique(); });
        model.Entity<Subject>(e => { e.Property(x => x.Name).HasMaxLength(150).IsRequired(); e.Property(x => x.Code).HasMaxLength(20).IsRequired(); e.HasIndex(x => x.Code).IsUnique(); e.ToTable(t => t.HasCheckConstraint("CK_Subject_WorkloadHours", "[WorkloadHours] > 0")); e.HasOne(x => x.Course).WithMany(x => x.Subjects).HasForeignKey(x => x.CourseId).OnDelete(DeleteBehavior.Restrict); });
        model.Entity<TimeSlot>(e => { e.Property(x => x.StartTime).HasColumnType("time"); e.Property(x => x.EndTime).HasColumnType("time"); e.ToTable(t => t.HasCheckConstraint("CK_TimeSlot_Range", "[EndTime] > [StartTime]")); e.HasIndex(x => new { x.Weekday, x.StartTime, x.EndTime }).IsUnique(); });
        model.Entity<ClassGroup>(e => { e.Property(x => x.Name).HasMaxLength(50).IsRequired(); e.ToTable(t => t.HasCheckConstraint("CK_ClassGroup_Semester", "[Semester] > 0")); e.HasOne(x => x.Subject).WithMany(x => x.ClassGroups).HasForeignKey(x => x.SubjectId).OnDelete(DeleteBehavior.Restrict); e.HasOne(x => x.Professor).WithMany(x => x.ClassGroups).HasForeignKey(x => x.ProfessorId).OnDelete(DeleteBehavior.Restrict); e.HasIndex(x => new { x.Name, x.SubjectId, x.Semester }).IsUnique(); });
        model.Entity<ScheduleEntry>(e => { e.HasOne(x => x.ClassGroup).WithMany(x => x.ScheduleEntries).HasForeignKey(x => x.ClassGroupId).OnDelete(DeleteBehavior.Cascade); e.HasOne(x => x.TimeSlot).WithMany(x => x.ScheduleEntries).HasForeignKey(x => x.TimeSlotId).OnDelete(DeleteBehavior.Restrict); e.HasIndex(x => new { x.ClassGroupId, x.TimeSlotId }).IsUnique(); });
        model.Entity<AppUser>(e => { e.Property(x => x.Name).HasMaxLength(150).IsRequired(); e.Property(x => x.Email).HasMaxLength(254).IsRequired(); e.Property(x => x.PasswordHash).IsRequired(); e.Property(x => x.Role).HasMaxLength(32).IsRequired(); e.HasIndex(x => x.Email).IsUnique(); });
    }
}
