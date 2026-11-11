using AcademicTimetabling.Api.Application;
using Microsoft.AspNetCore.Diagnostics;
using Microsoft.AspNetCore.Mvc;

namespace AcademicTimetabling.Api.Middleware;
public sealed class ApiExceptionHandler(ILogger<ApiExceptionHandler> logger) : IExceptionHandler
{
    public async ValueTask<bool> TryHandleAsync(HttpContext context, Exception exception, CancellationToken ct)
    {
        var (status, title) = exception switch { DomainValidationException => (StatusCodes.Status400BadRequest, "Regra de negócio violada"), KeyNotFoundException => (StatusCodes.Status404NotFound, "Recurso não encontrado"), _ => (StatusCodes.Status500InternalServerError, "Erro interno") };
        if (status == 500) logger.LogError(exception, "Erro não tratado");
        context.Response.StatusCode = status; await context.Response.WriteAsJsonAsync(new ProblemDetails { Status = status, Title = title, Detail = status == 500 ? "Ocorreu um erro inesperado." : exception.Message }, ct); return true;
    }
}
