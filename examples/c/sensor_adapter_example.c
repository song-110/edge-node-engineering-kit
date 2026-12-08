#include "edgekit/sensor.h"

#include <stdio.h>
#include <string.h>


typedef struct {
    double next_value;
    int32_t next_raw;
} mock_sensor_context;


static edgekit_result mock_probe(edgekit_sensor *sensor)
{
    return sensor->context == NULL ? EDGEKIT_ERR_PARAM : EDGEKIT_OK;
}


static edgekit_result mock_init(edgekit_sensor *sensor)
{
    (void)sensor;
    return EDGEKIT_OK;
}


static edgekit_result mock_read(
    edgekit_sensor *sensor,
    edgekit_sensor_value *value
)
{
    mock_sensor_context *context = sensor->context;

    if (context == NULL) {
        return EDGEKIT_ERR_PARAM;
    }
    value->timestamp_us = 1000000u;
    value->value = context->next_value;
    value->raw_value = context->next_raw;
    (void)snprintf(
        value->unit,
        sizeof(value->unit),
        "%s",
        "degC"
    );
    value->quality = 100u;
    value->status = EDGEKIT_SAMPLE_VALID;
    value->last_error = EDGEKIT_OK;
    return EDGEKIT_OK;
}


static edgekit_result mock_self_test(edgekit_sensor *sensor)
{
    return sensor->context == NULL ? EDGEKIT_ERR_IO : EDGEKIT_OK;
}


static edgekit_result mock_deinit(edgekit_sensor *sensor)
{
    (void)sensor;
    return EDGEKIT_OK;
}


static const edgekit_sensor_ops mock_ops = {
    .probe = mock_probe,
    .init = mock_init,
    .read = mock_read,
    .self_test = mock_self_test,
    .deinit = mock_deinit
};


void example_sensor_bind(
    edgekit_sensor *sensor,
    mock_sensor_context *context
)
{
    memset(sensor, 0, sizeof(*sensor));
    (void)snprintf(sensor->id, sizeof(sensor->id), "%s", "env.temperature.01");
    (void)snprintf(
        sensor->model,
        sizeof(sensor->model),
        "%s",
        "generic-i2c-temperature"
    );
    sensor->timeout_ms = 50u;
    sensor->context = context;
    sensor->ops = &mock_ops;
}
